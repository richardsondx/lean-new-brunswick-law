#!/usr/bin/env python3
"""Generator: cached laws.gnb.ca pages -> Lean shards + results.

Reads src-data/catalogue.json and the cached pages under
src-data/docs/{acts,regs}/ written by tools/fetch.py, parses each
instrument (English and French separately) into a structural
record, extracts cross-references, emits NbLaw/Index.lean and the
Gen/ shards, and writes the results/ files (counts and fault
lists). The modelling rules are declared in MODEL.md; the short
version:

- Structure comes from the Arbortext element ids the site itself
  assigns: `se:<label>` is a section (an underscore in the id is a
  decimal point in the label), `se:<label>-ss:<n>` a subsection,
  `se:<label>-p<n>:<x>` a paragraph, deeper suffixes are deeper
  subdivisions, `se:<label>-df:<slug>` a definition, and
  `sc-nb:<n>` opens the Nth schedule context. Section identity is
  (context, label); the context is "body" or "schN".
- Historical notes (`div.body.historicalnote`) are counted and
  excluded: their citations belong to the amending instruments,
  not to this one (federal lesson 1).
- References inside <table> elements are a separate class
  (federal lesson 3) and are counted in table-refs.csv only.
- External references come from the site's own hyperlinks
  (`a.hyperlien` to /en/document/... or /fr/document/...), which
  name the target instrument exactly, plus named-instrument
  citations in the text that resolve against the index.
- Internal references come from text patterns (section /
  subsection / paragraph and article / paragraphe / alinéa);
  ranged citations ("sections 5 to 8", "articles 5 à 8") are
  split into individual labels before any comparison
  (federal lesson 2).
- Definition references come from "definition of ..." /
  "définition de ..." patterns.

Usage:
  python3 tools/generate.py parse   # pages -> src-data/cache.json
  python3 tools/generate.py emit    # cache -> Gen/, NbLaw/Index.lean, results/
  python3 tools/generate.py all
"""
import json, os, re, sys, unicodedata
from html.parser import HTMLParser

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SRC = os.path.join(ROOT, "src-data")
GROUPS = ["en-acts", "en-regs", "fr-acts", "fr-regs"]

# ---------------- label handling ----------------

def canon_label(label):
    """Id form -> printed form: underscores are decimal points."""
    return label.replace("_", ".")


def expand_range(a, b):
    """Expand a numeric range '5'..'8' into individual labels.
    Returns [] when the endpoints are not plain integers or the
    range is implausibly wide (a citation error, kept as-is by the
    caller in that case)."""
    if re.fullmatch(r"\d+", a) and re.fullmatch(r"\d+", b):
        lo, hi = int(a), int(b)
        if 0 <= hi - lo <= 40:
            return [str(n) for n in range(lo, hi + 1)]
    return []


# ---------------- HTML tree ----------------

VOID = {"br", "img", "hr", "meta", "link", "input", "col"}


class Node:
    __slots__ = ("tag", "attrs", "children", "parent")

    def __init__(self, tag, attrs, parent):
        self.tag = tag
        self.attrs = dict(attrs)
        self.children = []       # Node or str
        self.parent = parent


class TreeParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("root", {}, None)
        self.cur = self.root

    def handle_starttag(self, tag, attrs):
        n = Node(tag, attrs, self.cur)
        self.cur.children.append(n)
        if tag not in VOID:
            self.cur = n

    def handle_startendtag(self, tag, attrs):
        self.cur.children.append(Node(tag, attrs, self.cur))

    def handle_endtag(self, tag):
        n = self.cur
        while n is not self.root and n.tag != tag:
            n = n.parent
        if n is not self.root:
            self.cur = n.parent

    def handle_data(self, data):
        self.cur.children.append(data)


def classes(node):
    return node.attrs.get("class", "").split()


def text_of(node, skip=None):
    out = []

    def walk(n):
        if skip is not None and skip(n):
            return
        for c in n.children:
            if isinstance(c, str):
                out.append(c)
            else:
                walk(c)

    walk(node)
    return " ".join(" ".join(out).split())


def is_note(node):
    return node.tag == "div" and "historicalnote" in classes(node)


def is_pv(node):
    """A previous-version snapshot element (id contains
    -pv-nb:): the site embeds the former text of amended
    provisions next to the current text. It is not part of
    the current consolidation (MODEL S12)."""
    return "-pv-nb:" in node.attrs.get("id", "")


def is_table(node):
    return node.tag == "table"


def iter_nodes(node):
    yield node
    for c in node.children:
        if not isinstance(c, str):
            yield from iter_nodes(c)


# ---------------- document structure parsing ----------------

SE_ID = re.compile(r"^se:([A-Za-z0-9_.]+)$")
SUB_ID = re.compile(r"^se:([A-Za-z0-9_.]+)-(.+)$")
SC_ID = re.compile(r"^sc(?:-nb)?:(\d+)$")


def sub_from_suffix(sec_label, suffix, node, lang="en"):
    """Convert a subdivision id suffix to (kind, full designator).
    Suffix forms: ss:1 | p1:a | ss:1-p1:a | df:<slug> | sp:... etc.
    The designator rebuilds the printed form, e.g. ss:1-p1:a ->
    (1)(a): underscores in the id are decimal points in print.
    The first paragraph level is kind p; deeper paragraph levels
    are subparagraphs, kind sp. Definitions return
    ('def', term text): a definition element may carry several
    quoted terms ("communication" and "communiquer"), and the
    defined term is the whole set joined as printed."""
    # a definition nested under a subsection path in the id
    # (se:9.03-ss:1-df:payment...) is still a definition
    df_part = None
    for part in suffix.split("-"):
        if part.startswith("df:"):
            df_part = part
            break
    if df_part is not None:
        suffix = suffix[suffix.index(df_part):]
    if suffix.startswith("df:"):
        # A repealed definition stub (the term plus a repeal
        # note, no definition body) is not a current
        # definition (MODEL S10). The body test runs on the
        # element's own text, excluding nested subdivision
        # elements: a live definition can contain a repealed
        # paragraph (C-18.1 "business", whose paragraph (c) is
        # repealed), and the marker inside that paragraph must
        # not condemn the whole definition. A body can open
        # with "means", "includes", "désigne", "s'entend" or
        # "comprend".
        def own_skip(n):
            return n is not node and bool(
                SUB_ID.match(n.attrs.get("id", "")))

        own = " ".join(text_of(node, skip=own_skip).split())
        has_repeal = any("repealed" in " ".join(classes(d))
                         for d in iter_nodes(node))
        # word-boundary match: "means," with a comma is still
        # a body (M-10 "nearest relative ... means, in the
        # case of a child ...")
        if has_repeal and not re.search(
                r"\b(means|includes|désigne|s'entend|comprend)\b",
                own):
            return ("def", None)
        terms = []

        def grab(n):
            if "text-current" in classes(n):
                t = " ".join(text_of(n).split()).strip(" “”«»\"")
                if t:
                    terms.append(t)
                return
            for c in n.children:
                if not isinstance(c, str):
                    grab(c)

        grab(node)
        if not terms and re.search(r"-p\d+:", suffix):
            # the definition element itself carries no id on
            # this site variant; only its paragraphs do
            # (M-6.1 "medical treatment"). The term sits in a
            # text-current span of the enclosing definitions
            # block: take it from the nearest such ancestor.
            anc = node.parent
            for _ in range(5):
                if anc is None:
                    break
                grab(anc)
                if terms:
                    break
                anc = anc.parent
        if terms:
            conj = " et " if lang == "fr" else " and "
            term = conj.join(terms)
            return ("def", term)
        t = text_of(node)
        m = re.search(r"[“«\"]([^”»\"]+)[”»\"]", t)
        term = (m.group(1) if m else suffix[3:]).strip()
        return ("def", term)
    if suffix == "sh":
        return (None, None)   # section heading marker, not a subdivision
    parts = suffix.split("-")
    desig = ""
    kind = "ss"
    p_depth = 0
    for p in parts:
        if p.startswith("ss:"):
            desig += f"({canon_label(p[3:])})"
            kind = "ss"
        elif re.match(r"^p\d+:", p):
            desig += f"({canon_label(p.split(':', 1)[1])})"
            p_depth += 1
            kind = "p" if p_depth == 1 else "sp"
        elif p.startswith("sp:"):
            desig += f"({canon_label(p[3:])})"
            kind = "sp"
        elif p.startswith("cl:"):
            desig += f"({canon_label(p[3:])})"
            kind = "cl"
        elif re.match(r"^[a-z]+:", p):
            desig += f"({canon_label(p.split(':', 1)[1])})"
            kind = p.split(":", 1)[0]
        else:
            desig += f"({canon_label(p)})"
    return (kind, desig)


def parse_page(html, lang):
    """Parse one showfulldoc page into a structural record."""
    tp = TreeParser()
    tp.feed(html)
    root = tp.root
    sections = []          # [{ctx,label,subs:[str],_node}]
    cur_ctx = "body"
    notes = 0
    sec_nodes = {}         # id(node) -> section record
    order = []

    for node in iter_nodes(root):
        nid = node.attrs.get("id", "")
        m = SC_ID.match(nid)
        if m and node.tag == "div":
            cur_ctx = f"sch{m.group(1)}"
            continue
        m = SE_ID.match(nid)
        if m and node.tag == "div":
            label = canon_label(m.group(1))
            rec = {"ctx": cur_ctx, "label": label, "subs": [], "defs": [],
                   "_node": node, "_text": "", "_tabletext": ""}
            sections.append(rec)
            sec_nodes[id(node)] = rec
            order.append(rec)
            continue

    # subdivisions: any descendant id under a section container,
    # except elements nested inside a definition element: a
    # definition's own paragraphs are part of the definition,
    # not subdivisions of the section (MODEL S10)
    def walk_subs(n):
        for c in n.children:
            if isinstance(c, str):
                continue
            if is_pv(c):
                continue
            yield c
            cm = SUB_ID.match(c.attrs.get("id", ""))
            if cm and any(p.startswith("df:")
                          for p in cm.group(2).split("-")):
                continue
            yield from walk_subs(c)

    for rec in sections:
        node = rec["_node"]
        seen_sub = set()
        for sub in walk_subs(node):
            sid = sub.attrs.get("id", "")
            m = SUB_ID.match(sid)
            if m and canon_label(m.group(1)) == rec["label"]:
                kind, desig = sub_from_suffix(rec["label"], m.group(2), sub, lang)
                if kind is None:
                    continue
                if kind == "def":
                    if not desig:
                        continue
                    if desig not in rec["defs"]:
                        rec["defs"].append(desig)
                    enc = f"def:{desig}"
                else:
                    enc = f"{kind}:{desig}"
                if enc not in seen_sub:
                    seen_sub.add(enc)
                    rec["subs"].append(enc)
        # text: full text minus notes; table text separately.
        # A section repealed in full prints only its heading
        # and a repeal note: it carries no operative text, so
        # no references are extracted from it (MODEL S11; the
        # model audit found a definition reference taken from
        # the heading of a repealed section).
        def skip_notes(n):
            return is_note(n) or is_table(n) or is_pv(n)
        rec["_text"] = text_of(node, skip=skip_notes)
        if re.match(r"^\S+\s+Repealed\s*:", rec["_text"]) or \
                " Repealed: " in rec["_text"][:200] and \
                len(rec["_text"]) < 400:
            rec["_text"] = ""
            rec["_repealed"] = True
        tbl_texts = []
        for sub in iter_nodes(node):
            if is_table(sub):
                tbl_texts.append(text_of(sub, skip=is_pv))
        rec["_tabletext"] = " ".join(tbl_texts)

    # front matter: text under mainContent before the first section,
    # and schedule text outside sections (kept for table refs only)
    front = ""
    main = None
    for node in iter_nodes(root):
        if node.attrs.get("id", "").startswith("mainContent"):
            main = node
            break
    if main is not None:
        first_sec = sections[0]["_node"] if sections else None
        buf = []

        def walk_front(n):
            if first_sec is not None and n is first_sec:
                return True
            if is_note(n):
                return False
            for c in n.children:
                if isinstance(c, str):
                    buf.append(c)
                elif walk_front(c):
                    return True
            return False

        walk_front(main)
        front = " ".join(" ".join(buf).split())

    # document-level tables outside any section (schedule tables
    # are the common case): their references are the table class
    doc_tables = []
    doc_table_links = []
    sec_node_ids = {id(s["_node"]) for s in sections}

    def in_section(n):
        while n is not None:
            if id(n) in sec_node_ids:
                return True
            n = n.parent
        return False

    for node in iter_nodes(root):
        if is_table(node) and not in_section(node):
            doc_tables.append(text_of(node))
            for a in iter_nodes(node):
                if a.tag == "a":
                    mm = DOC_HREF.match(a.attrs.get("href", ""))
                    if mm:
                        import urllib.parse
                        doc_table_links.append(
                            urllib.parse.unquote(mm.group(1)).strip().rstrip("/"))
    # historical notes are counted document-wide: notes also
    # sit in the front matter and after the last section, and
    # the first count (inside sections only) understated the
    # total (47,597 against 52,809 raw note divs; the model
    # audit caught it, O-0.5 has 32 notes, not 24)
    notes = sum(1 for n in iter_nodes(root) if is_note(n))
    return {"sections": sections, "front": front, "notes": notes,
            "tabletext": " ".join(doc_tables), "tablelinks": doc_table_links}


# ---------------- reference extraction ----------------

def norm_name(s):
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def build_name_index(catalogue):
    idx = {}
    for e in catalogue:
        idx.setdefault(norm_name(e["title_en"]), e["chapter"])
    return idx


def build_name_index_fr(catalogue):
    idx = {}
    for e in catalogue:
        t = e.get("title_fr")
        if t:
            idx.setdefault(norm_name(t), e["chapter"])
    return idx


ENABLING_EN = re.compile(
    r"under (?:section|subsection|paragraph)?[^.]{0,70}?of the "
    r"([A-Z][^.]{2,90}?(?:Act|Code))(?![A-Za-z])")
ENABLING_EN2 = re.compile(
    r"REGULATION [0-9\-]+ under the ([A-Z][^.]{2,90}?(?:Act|Code))(?![A-Za-z])")
ENABLING_FR = re.compile(
    r"[Ee]n vertu de [^.]{0,90}?de la (Loi [^.]{2,90}?)(?=,| établit|\.)")
ENABLING_FR2 = re.compile(
    r"RÈGLEMENT [0-9\-]+ (?:établi )?(?:pris )?en vertu de la "
    r"(Loi [^.]{2,90}?)(?=,|\(|\.)")
ENABLING_FR3 = re.compile(
    r"[Ee]n vertu de l'article [0-9.]+ de la (Loi [^.]{2,90}?)(?=,|\.)")


def find_enabling(front, lang, name_index):
    pats = (ENABLING_EN, ENABLING_EN2) if lang == "en" else \
        (ENABLING_FR2, ENABLING_FR, ENABLING_FR3)
    for pat in pats:
        m = pat.search(front)
        if m:
            name = " ".join(m.group(1).split())
            got = name_index.get(norm_name(name))
            if got:
                return got
    return None


AMEND_EN = re.compile(r"^An Act to Amend (?:the )?(.+)$")
AMEND_FR = re.compile(r"^Loi modifiant (?:la |le |l')?(.+)$")


def find_amended(entry, lang, name_index):
    """For an amending Act, the instrument its 'of the Act'
    citations name: read from the Act's own title."""
    t = entry["title_en"] if lang == "en" else (entry.get("title_fr") or "")
    m = (AMEND_EN if lang == "en" else AMEND_FR).match(t.strip())
    if not m:
        return None
    name = " ".join(m.group(1).split())
    if lang == "fr" and not name.startswith(("Loi", "Code")):
        name = "Loi " + name if not name.startswith("loi") else name
    return name_index.get(norm_name(name), name)


# internal reference patterns; each yields section labels
INT_PATTERNS = [
    # EN ranged: sections 5 to 8 / sections 5-8
    (re.compile(r"\bsections?\s+(\d+(?:\.\d+)?)\s*(?:to|–|-)\s*(\d+(?:\.\d+)?)", re.I), "range"),
    # FR ranged: articles 5 à 8
    (re.compile(r"\barticles?\s+(\d+(?:[.,]\d+)?)\s*(?:à|au)\s*(\d+(?:[.,]\d+)?)", re.I), "range"),
    # EN single with subdivisions: section 12, sections 27 and 28,
    # subsection 12(3), paragraph 12(1)(a). Plurals included: the
    # first golden run missed "sections 27 and 28" entirely
    # because only the singular keyword was listed.
    (re.compile(r"\b(?:sections?|subsections?|paragraphs?|clauses?|subclauses?)\s+(\d+(?:\.\d+)?)(?:\s*\([^)]*\))*", re.I), "single"),
    # FR single: article 12, articles 36 et 41, paragraphe 12(3).
    # sous-alinéa and division added after the model audit found
    # the raw text using both often.
    (re.compile(r"\b(?:articles?|paragraphes?|alinéas?|sous-alinéas?|dispositions?|divisions?)\s+(\d+(?:[.,]\d+)?)(?:\s*\([^)]*\))*", re.I), "single"),
]

DEF_PATTERNS = [
    re.compile(r"\bdefinition of\s*[“\"]([^”\"]+)[”\"]", re.I),
    re.compile(r"\bdefinition\s*[“\"]([^”\"]+)[”\"]\s*(?:means|refers)", re.I),
    re.compile(r"\bdéfinition de\s*[«\"]([^»\"]+)[»\"]", re.I),
    re.compile(r"\bau sens de la définition de\s*[«\"]([^»\"]+)[»\"]", re.I),
]

DOC_HREF = re.compile(r"^/(?:en|fr)/document/(?:cs|cr|lc|rc)/(.+)$")


EN_NAMED = re.compile(
    r"\s*(?:\([^)]*\)\s*)?(?:inclusive\s+)?of the ([A-Z][A-Za-zÀ-ÿ'’\- ]{2,80}?"
    r"(?:Act|Code|Charter|Regulations?|Rules))(?![A-Za-z])")
EN_THE_ACT = re.compile(r"\s*(?:\([^)]*\)\s*)?of (the|this) Act\b")
FR_NAMED = re.compile(
    r"\s*(?:\([^)]*\)\s*)?(?:inclusivement\s+)?(?:de la|du|des)\s+"
    r"(Loi [^,;.()]{2,70}?|Code [^,;.()]{2,50}?|Règlement [^,;.()]{2,70}?)"
    r"(?=,|;|\.|$|\s+est\b|\s+a été|\s+précitée|\s*\(|\s+doit\b|\s+à\b)")
FR_THE_ACT = re.compile(r"\s*(?:\([^)]*\)\s*)?de la (Loi|loi|présente loi)\b")


def plausible_name(name, lang):
    """Reject name captures that are really running text: a real
    instrument name is short, has no digits or parentheses, and
    in French starts with Loi sur / Loi relative / Code /
    Règlement or is a short Loi form."""
    if len(name) > 70 or re.search(r"[0-9()]", name):
        return False
    if lang == "fr":
        # reject clause fragments the name pattern can capture
        # ("Loi qu'il a reçue", "Loi fédérale ni"): after "Loi"
        # a title continues with a connector (sur, relative,
        # de...), a level word (fédérale, provinciale), or a
        # capitalized word, and never contains " ni "
        if " ni " in name or name.endswith(" ni"):
            return False
        m2 = re.match(r"^Loi (\S+)", name)
        if m2 and not (m2.group(1)[0].isupper() or m2.group(1).lower() in
                       ("sur", "relative", "concernant", "de", "du", "des",
                        "d'", "portant", "modifiant", "fédérale",
                        "provinciale")):
            return False
        return bool(re.match(
            r"^(Loi (sur|relative|concernant|de|du|des|portant|modifiant|fédérale|provinciale)|"
            r"Code [a-zà-ÿ'’\- ]+|Règlement [a-zà-ÿ'’\- ]+|Loi [A-ZÀ-Þ][a-zà-ÿ'’\- ]{1,40})$",
            name))
    return True


def extract_refs(rec, lang, name_index, chapters_set,
                 is_reg=False, enabling=None, amended=None):
    """Extract references for one parsed instrument record.
    Returns (internal, external, defrefs, table_counts, citations)
    where the first three are (site, target) lists.

    Name attachment (MODEL R2a): a provision citation whose text
    attaches it to a named instrument ("section 28 of the
    Assessment Act", "article 172 de la Loi sur la gouvernance
    locale") is an external reference to that instrument, never
    an internal one. "of the Act" in a regulation names the
    enabling Act; in an Act it names the Act itself (internal).
    "of this Act" / "de la présente loi" is internal."""
    internal, external, defrefs = [], [], []
    citations = []         # {site, kind, target, name, context} for measurement tools
    table_counts = {"internal": 0, "external": 0, "defRefs": 0, "total": 0}

    def site_of(sec):
        return "frontmatter" if sec is None else f"{sec['ctx']}:{sec['label']}"

    def attach(text, m):
        """Classify a provision citation by what follows it.
        Returns ('internal', None) or ('external', target).
        `m` may be a match or a (start, end) pair."""
        end = m.end() if hasattr(m, "end") else m[1]
        tail = text[end:end + 180]
        if lang == "en":
            mm = EN_NAMED.match(tail)
            if mm:
                name = " ".join(mm.group(1).split())
                if plausible_name(name, lang):
                    return ("external", name_index.get(norm_name(name), name))
            mm = EN_THE_ACT.match(tail)
            if mm:
                if mm.group(1) == "this":
                    return ("internal", None)
                if is_reg:
                    return ("external", enabling or "the Act")
                if amended:
                    return ("external", amended)
                return ("internal", None)
        else:
            mm = FR_NAMED.match(tail)
            if mm:
                name = " ".join(mm.group(1).split())
                if plausible_name(name, lang):
                    return ("external", name_index.get(norm_name(name), name))
            mm = FR_THE_ACT.match(tail)
            if mm:
                if mm.group(1) == "présente loi":
                    return ("internal", None)
                if is_reg:
                    return ("external", enabling or "la Loi")
                if amended:
                    return ("external", amended)
                return ("internal", None)
        return ("internal", None)

    SENT_END = re.compile(r"(?<=[.;])\s+(?=[A-ZÀ-Þ(])")

    def sentence_attach(sent):
        """Sentence-level attachment (MODEL R2b): when a whole
        sentence attaches its citations to a named instrument
        ('sections 6 to 10, subsection 15(2) and sections 21 to
        25 of the Federal Guidelines' style, attachment at the
        end of a list), every citation in the sentence that has
        no attachment of its own takes the sentence's."""
        if lang == "en":
            mm = EN_NAMED.search(sent)
            if mm:
                name = " ".join(mm.group(1).split())
                if plausible_name(name, lang):
                    return name_index.get(norm_name(name), name)
            if re.search(r"\bof the Act\b", sent) and \
                    not re.search(r"\bof this Act\b", sent):
                if is_reg:
                    return enabling or "the Act"
                if amended:
                    return amended
        else:
            mm = FR_NAMED.search(sent)
            if mm:
                name = " ".join(mm.group(1).split())
                if plausible_name(name, lang):
                    return name_index.get(norm_name(name), name)
            if re.search(r"\bde la Loi\b|\bde la loi\b", sent) and \
                    not re.search(r"\bde la présente loi\b", sent):
                if is_reg:
                    return enabling or "la Loi"
                if amended:
                    return amended
        return None

    def scan_text(text, site, in_table=False):
        loc_int, loc_ext, loc_def = [], [], []
        # sentence spans for the R2b fallback
        spans = []
        pos = 0
        for mm in SENT_END.finditer(text):
            spans.append((pos, mm.start() + 1))
            pos = mm.end()
        spans.append((pos, len(text)))
        sent_att = {}
        for (a, b) in spans:
            sat = None if in_table else sentence_attach(text[a:b])
            if sat:
                sent_att[(a, b)] = sat

        def fallback(m):
            for (a, b), sat in sent_att.items():
                if a <= m.start() < b:
                    return sat
            return None

        CONT = re.compile(
            r"\s*(?:,|;|\band\b|\bet\b|\bou\b)\s*"
            r"(?:sections?|articles?|paragraphes?|alinéas?|subsections?|paragraphs?)?\s*"
            r"(\d+(?:[.,]\d+)?)(?:\s*\([^)]*\))*")
        for pat, kind in INT_PATTERNS:
            for m in pat.finditer(text):
                ctx = text[max(0, m.start() - 90):m.end() + 90]
                if kind == "range":
                    a = m.group(1).replace(",", ".")
                    b = m.group(2).replace(",", ".")
                    labels = expand_range(a.split(".")[0] if "." in a else a,
                                          b.split(".")[0] if "." in b else b)
                    if labels and "." not in a and "." not in b:
                        labs = labels
                    else:
                        labs = [a, b]
                    list_end = m.end()
                else:
                    labs = [m.group(1).replace(",", ".")]
                    list_end = m.end()
                    # list continuation: "sections 27 and 28",
                    # "articles 36 et 41" - the later items carry
                    # no keyword of their own (MODEL R3a)
                    while True:
                        cm = CONT.match(text, list_end)
                        if not cm:
                            break
                        labs.append(cm.group(1).replace(",", "."))
                        list_end = cm.end()
                cls, ext_tgt = ("internal", None) if in_table else \
                    attach(text, (m.start(), list_end))
                if cls == "internal" and not in_table:
                    sat = fallback(m)
                    if sat:
                        cls, ext_tgt = ("external", sat)
                for lab in labs:
                    if cls == "external":
                        if not in_table:
                            external.append((site, ext_tgt))
                            citations.append({"site": site, "kind": "external",
                                                "target": ext_tgt, "name": ext_tgt,
                                                "context": ctx})
                        else:
                            table_counts["external"] += 1
                            table_counts["total"] += 1
                    else:
                        loc_int.append((site, lab))
                        if not in_table:
                            citations.append({"site": site, "kind": "internal",
                                                "target": lab, "name": "",
                                                "context": ctx})
        # R2c: a bare subsection citation inside a section
        # ("Subsection (1) does not apply...", "Le paragraphe
        # (1) ne s'applique pas...") cites that section's own
        # subsection: an internal reference to the citing
        # section itself. Not when it names its section
        # ("subsection (1) of section 5" is caught above).
        if not in_table and ":" in site and not site.startswith("front"):
            own = site.split(":", 1)[1]
            bare = (r"\bsubsection\s*\(\d+(?:\.\d+)?\)"
                    r"(?!\s*of\s+(?:section|the))") if lang == "en" else \
                   (r"\bparagraphe\s*\(\d+(?:\.\d+)?\)"
                    r"(?!\s*(?:de l'article|du présent article))")
            for m in re.finditer(bare, text, re.I):
                loc_int.append((site, own))
                citations.append({"site": site, "kind": "internal",
                                  "target": own, "name": "",
                                  "context": text[max(0, m.start() - 90):m.end() + 90]})
        for pat in DEF_PATTERNS:
            for m in pat.finditer(text):
                term = m.group(1).strip()
                loc_def.append((site, term))
                if not in_table:
                    citations.append({"site": site, "kind": "defref",
                                        "target": term, "name": "",
                                        "context": text[max(0, m.start() - 90):m.end() + 90]})
        if in_table:
            table_counts["internal"] += len(loc_int)
            table_counts["defRefs"] += len(loc_def)
            table_counts["total"] += len(loc_int) + len(loc_def)
        else:
            internal.extend(loc_int)
            defrefs.extend(loc_def)

    def scan_links(node, site, in_table=False):
        for sub in iter_nodes(node):
            p, inside_pv = sub, False
            while p is not None:
                if is_pv(p):
                    inside_pv = True
                    break
                p = p.parent
            if inside_pv:
                continue
            if sub.tag == "a":
                href = sub.attrs.get("href", "")
                m = DOC_HREF.match(href)
                if m:
                    import urllib.parse
                    tgt = urllib.parse.unquote(m.group(1)).strip().rstrip("/")
                    if in_table:
                        table_counts["external"] += 1
                        table_counts["total"] += 1
                    else:
                        external.append((site, tgt))
                        citations.append({"site": site, "kind": "external",
                                            "target": tgt,
                                            "name": text_of(sub),
                                            "context": text_of(sub)})

    # document-level tables (schedule tables outside sections)
    if rec.get("tabletext"):
        before = dict(table_counts)
        scan_text(rec["tabletext"], "frontmatter", in_table=True)
        table_counts["external"] += len(rec.get("tablelinks", []))
        table_counts["total"] += len(rec.get("tablelinks", []))
    # front matter
    scan_text(rec["front"], "frontmatter")
    for sec in rec["sections"]:
        site = site_of(sec)
        scan_text(sec["_text"], site)
        scan_links(sec["_node"], site)
        if sec["_tabletext"]:
            scan_text(sec["_tabletext"], site, in_table=True)
            for sub in iter_nodes(sec["_node"]):
                if is_table(sub):
                    scan_links(sub, site, in_table=True)
    return internal, external, defrefs, table_counts, citations


# ---------------- position resolution (mirrors Basic.lean) ----------------

def site_ctx(site):
    return "body" if site == "frontmatter" else site.split(":", 1)[0]


def target_pair(site, tgt):
    if ":" in tgt:
        c, l = tgt.split(":", 1)
        return (c, l)
    return (site_ctx(site), tgt)


def resolve_pair(sections, site, tgt):
    want = target_pair(site, tgt)
    for s in sections:
        if (s["ctx"], s["label"]) == want:
            return want
    return None


# ---------------- collection ----------------

def collect():
    catalogue = json.load(open(os.path.join(SRC, "catalogue.json")))
    name_indexes = {"en": build_name_index(catalogue),
                    "fr": build_name_index_fr(catalogue)}
    name_index = name_indexes["en"]
    chapters_set = {e["chapter"] for e in catalogue}
    groups = {g: [] for g in GROUPS}
    excluded = []
    notes_total = 0
    for e in catalogue:
        kind = e["kind"]
        for lang in ("en", "fr"):
            safe = re.sub(r"[^A-Za-z0-9._-]+", "_", e["chapter"])
            path = os.path.join(SRC, "docs", kind, f"{safe}.{lang}.html")
            if not os.path.exists(path):
                excluded.append(f"{lang}-{kind}:{e['chapter']} (not fetched)")
                continue
            html = open(path, encoding="utf-8", errors="replace").read()
            parsed = parse_page(html, lang)
            rec = {
                "chapter": e["chapter"],
                "title": e["title_en"],
                "kind": kind,
                "lang": lang,
                "sections": [{"ctx": s["ctx"], "label": s["label"],
                              "subs": s["subs"]} for s in parsed["sections"]],
                "defs": sorted({d for s in parsed["sections"] for d in s["defs"]}),
                "notes": parsed["notes"],
            }
            enabling = None
            if kind == "regs":
                enabling = find_enabling(parsed["front"], lang,
                                         name_indexes[lang])
            amended = None
            if kind == "acts":
                amended = find_amended(e, lang, name_indexes[lang])
            internal, external, defrefs, tc, cites = extract_refs(
                {"front": parsed["front"], "sections": parsed["sections"],
                 "tabletext": parsed.get("tabletext", ""),
                 "tablelinks": parsed.get("tablelinks", [])},
                lang, name_indexes[lang], chapters_set,
                is_reg=(kind == "regs"), enabling=enabling,
                amended=amended)
            rec["internalRefs"] = [list(r) for r in dict.fromkeys(internal)]
            rec["externalRefs"] = [list(r) for r in dict.fromkeys(external)]
            rec["defRefs"] = [list(r) for r in dict.fromkeys(defrefs)]
            rec["tableRefs"] = tc
            rec["citations"] = [{**c, "group": f"{lang}-{kind}",
                                 "chapter": e["chapter"]} for c in cites]
            notes_total += parsed["notes"]
            groups[f"{lang}-{kind}"].append(rec)
    return groups, excluded, notes_total


# ---------------- Lean emission (mirrors the Manitoba generator) ----------------

def esc(s):
    return (s.replace("\\", "\\\\").replace('"', '\\"')
             .replace("\n", " ").replace("\r", " "))


def lean_str(s):
    return '"' + esc(s) + '"'


def lean_str_list(xs):
    return "[" + ", ".join(lean_str(x) for x in xs) + "]"


def lean_pairs(xs):
    return "[" + ", ".join(f"({lean_str(a)}, {lean_str(b)})" for a, b in xs) + "]"


CHUNK = 250


def chunked(name, items, render):
    if len(items) <= CHUNK:
        return [], render[0](items)
    lines, names = [], []
    for ci in range(0, len(items), CHUNK):
        nm = f"{name}_{ci // CHUNK}"
        lines.append(f"def {nm} : {render[1]} := {render[0](items[ci:ci + CHUNK])}")
        names.append(nm)
    return lines, " ++ ".join(names)


def lean_triples(xs):
    return "[" + ", ".join("(%s, %s, %d)" % (lean_str(a), lean_str(b), n) for a, b, n in xs) + "]"


ITEM_BUDGET = 2000


def lean_instr(rec, idx, ext_triples, int_triples, defr_triples):
    lines = []
    sec_chunks, cur, cur_items = [], [], 0
    for s in rec["sections"]:
        item = "{ ctx := %s, label := %s, subs := %s }" % (
            lean_str(s["ctx"]), lean_str(s["label"]), lean_str_list(s["subs"]))
        w = 1 + len(s["subs"])
        if cur and cur_items + w > ITEM_BUDGET:
            sec_chunks.append(cur)
            cur, cur_items = [], 0
        cur.append(item)
        cur_items += w
    if cur:
        sec_chunks.append(cur)
    if len(sec_chunks) <= 1:
        sec_expr = "[" + ", ".join(sec_chunks[0] if sec_chunks else []) + "]"
    else:
        names = []
        for ci, ch in enumerate(sec_chunks):
            nm = f"instr_{idx}_sections_{ci}"
            lines.append("def %s : List Section := [%s]" % (nm, ", ".join(ch)))
            names.append(nm)
        sec_expr = " ++ ".join(names)
    trip_type = "List (String × String × Nat)"
    l2, defs_expr = chunked(f"instr_{idx}_defs", rec["defs"],
                            (lambda xs: lean_str_list(xs), "List String"))
    lines += l2
    if not l2:
        defs_expr = lean_str_list(rec["defs"])
    l2, int_expr = chunked(f"instr_{idx}_internalRefs", int_triples,
                           (lambda ys: lean_triples(ys), trip_type))
    lines += l2
    if not l2:
        int_expr = lean_triples(int_triples)
    l2, defr_expr = chunked(f"instr_{idx}_defRefs", defr_triples,
                            (lambda ys: lean_triples(ys), trip_type))
    lines += l2
    if not l2:
        defr_expr = lean_triples(defr_triples)
    l2, ext_expr = chunked(f"instr_{idx}_externalRefs", ext_triples,
                           (lambda ys: lean_triples(ys), trip_type))
    lines += l2
    if not l2:
        ext_expr = lean_triples(ext_triples)
    lines.append("def instr_%d : Instr := { chapter := %s, title := %s, sections := %s, "
                 "defs := %s, internalRefs := %s, externalRefs := %s, defRefs := %s }"
                 % (idx, lean_str(rec["chapter"]), lean_str(rec["title"]),
                    sec_expr, defs_expr, int_expr, ext_expr, defr_expr))
    return "\n".join(lines)


def faults(rec, chpos):
    internal = [r for r in rec["internalRefs"]
                if resolve_pair(rec["sections"], r[0], r[1]) is None]
    external = [r for r in rec["externalRefs"] if r[1] not in chpos]
    dset = set(rec["defs"])
    defrefs = [r for r in rec["defRefs"] if r[1] not in dset]
    return internal, external, defrefs


def weight(rec):
    nsubs = sum(len(s["subs"]) for s in rec["sections"])
    nrefs = len(rec["internalRefs"]) + len(rec["externalRefs"]) + len(rec["defRefs"])
    return 30 * len(rec["sections"]) + nsubs + 15 * nrefs + 200


def emit(groups, excluded, notes_total):
    os.makedirs(os.path.join(ROOT, "Gen"), exist_ok=True)
    for stale in os.listdir(os.path.join(ROOT, "Gen")):
        if stale.endswith(".lean"):
            os.remove(os.path.join(ROOT, "Gen", stale))
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    chapters = {}
    for lang in ("en", "fr"):
        ch = []
        for g in (f"{lang}-acts", f"{lang}-regs"):
            ch += [r["chapter"] for r in groups[g]]
        chapters[lang] = ch
    with open(os.path.join(ROOT, "NbLaw", "Index.lean"), "w") as f:
        f.write("/-! Generated by tools/generate.py from the New Brunswick\n"
                "    Acts and Regulations instrument index (chapters and\n"
                "    regulation numbers, by language). Do not edit by hand. -/\n")
        f.write("namespace NbLaw\n\n")
        for lang in ("en", "fr"):
            ch = chapters[lang]
            chunks = [ch[i:i + 400] for i in range(0, len(ch), 400)] or [[]]
            for ci, chunk in enumerate(chunks):
                f.write(f"def chapters{lang.upper()}Part{ci} : List String :=\n  {lean_str_list(chunk)}\n\n")
            joined = f"chapters{lang.upper()}Part{len(chunks) - 1}"
            for ci in range(len(chunks) - 2, -1, -1):
                joined = f"chapters{lang.upper()}Part{ci} ++ ({joined})"
            f.write(f"def chapters{lang.upper()} : List String :=\n  {joined}\n\n")
        f.write("end NbLaw\n")
    results = {"instruments": {}, "sections": 0,
               "sectionsByLang": {"en": 0, "fr": 0},
               "subdivisions": 0, "internalRefs": 0, "externalRefs": 0,
               "defRefs": 0,
               "tableRefs": {"internal": 0, "external": 0, "defRefs": 0, "total": 0},
               "faults": {"internal": 0, "external": 0, "defRefs": 0,
                          "duplicates": 0},
               "excluded": excluded, "notesExcluded": notes_total,
               "divergences": 0, "shards": 0}
    fault_rows = {"internal": [], "external": [], "defRefs": []}
    table_rows, dup_rows, div_rows = [], [], []
    gid = 0
    shard_files = []
    for gname in GROUPS:
        lang = gname[:2]
        recs = groups[gname]
        results["instruments"][gname] = len(recs)
        chpos = {}
        for pos, c in enumerate(chapters[lang]):
            chpos.setdefault(c, pos)
        shards, cur, curw = [], [], 0
        for rec in recs:
            w = weight(rec)
            if cur and curw + w > 120000:
                shards.append(cur)
                cur, curw = [], 0
            cur.append(rec)
            curw += w
        if cur:
            shards.append(cur)
        for si, shard in enumerate(shards, 1):
            name = f"{gname}-{si:02d}"
            shard_files.append(name)
            lines = [f"-- Generated shard {name} by tools/generate.py. Do not edit by hand.",
                     "import NbLaw.Basic", "import NbLaw.Index", "",
                     "set_option maxRecDepth 8192", "set_option maxHeartbeats 0", "",
                     "namespace NbLaw.Gen", ""]
            for rec in shard:
                gid += 1
                fi, fe, fd = faults(rec, chpos)
                ext_triples = [(site, tgt, chpos.get(tgt, len(chapters[lang])))
                               for site, tgt in rec["externalRefs"]]
                pairpos = {}
                for pos, s in enumerate(rec["sections"]):
                    pairpos.setdefault((s["ctx"], s["label"]), pos)

                def int_triple(site, tgt, rec=rec, pairpos=pairpos):
                    rp = resolve_pair(rec["sections"], site, tgt)
                    if rp is None:
                        return (site, tgt, len(rec["sections"]))
                    spelled = (tgt if ":" in tgt or rp[0] == site_ctx(site)
                               else f"{rp[0]}:{rp[1]}")
                    return (site, spelled, pairpos.get(rp, len(rec["sections"])))

                int_triples = [int_triple(site, tgt) for site, tgt in rec["internalRefs"]]
                defpos = {}
                for pos, t in enumerate(rec["defs"]):
                    defpos.setdefault(t, pos)
                defr_triples = [(site, term, defpos.get(term, len(rec["defs"])))
                                for site, term in rec["defRefs"]]
                lines.append(lean_instr(rec, gid, ext_triples, int_triples, defr_triples))
                lines.append(f"theorem instr_{gid}_internal : internalFaults instr_{gid} = {lean_pairs(fi)} := by decide")
                lines.append(f"theorem instr_{gid}_external : externalFaults chapters{lang.upper()} instr_{gid} = {lean_pairs(fe)} := by decide")
                lines.append(f"theorem instr_{gid}_defrefs : defRefFaults instr_{gid} = {lean_pairs(fd)} := by decide")
                lines.append("")
                results["sections"] += len(rec["sections"])
                results["sectionsByLang"][lang] += len(rec["sections"])
                results["subdivisions"] += sum(len(s["subs"]) for s in rec["sections"])
                results["internalRefs"] += len(rec["internalRefs"])
                results["externalRefs"] += len(rec["externalRefs"])
                results["defRefs"] += len(rec["defRefs"])
                for k in ("internal", "external", "defRefs", "total"):
                    results["tableRefs"][k] += rec["tableRefs"][k]
                results["faults"]["internal"] += len(fi)
                results["faults"]["external"] += len(fe)
                results["faults"]["defRefs"] += len(fd)
                for site, tgt in fi:
                    fault_rows["internal"].append((gname, rec["chapter"], site, tgt))
                for site, tgt in fe:
                    fault_rows["external"].append((gname, rec["chapter"], site, tgt))
                for site, tgt in fd:
                    fault_rows["defRefs"].append((gname, rec["chapter"], site, tgt))
                for (site, tgt), cnt in {(r[0], r[1]): rec["tableRefs"] for r in []}.items():
                    pass
                seen = {}
                for s in rec["sections"]:
                    key = (s["ctx"], s["label"])
                    if key in seen:
                        dup_rows.append((gname, rec["chapter"], s["ctx"], s["label"]))
                        results["faults"]["duplicates"] += 1
                    seen[key] = True
                if rec["tableRefs"]["total"]:
                    table_rows.append((gname, rec["chapter"],
                                       rec["tableRefs"]["internal"],
                                       rec["tableRefs"]["external"],
                                       rec["tableRefs"]["defRefs"],
                                       rec["tableRefs"]["total"]))
            lines.append("end NbLaw.Gen")
            with open(os.path.join(ROOT, "Gen", f"{name}.lean"), "w") as f:
                f.write("\n".join(lines) + "\n")
    # divergences: EN vs FR section identity sets per instrument
    by_key = {}
    for gname in GROUPS:
        lang = gname[:2]
        kind = gname[3:]
        for rec in groups[gname]:
            by_key.setdefault((kind, rec["chapter"]), {})[lang] = rec
    for (kind, chapter), pair in sorted(by_key.items()):
        if "en" in pair and "fr" in pair:
            en_ids = {(s["ctx"], s["label"]) for s in pair["en"]["sections"]}
            fr_ids = {(s["ctx"], s["label"]) for s in pair["fr"]["sections"]}
            for ctx, lab in sorted(en_ids - fr_ids):
                div_rows.append((kind, chapter, "en-only", ctx, lab))
            for ctx, lab in sorted(fr_ids - en_ids):
                div_rows.append((kind, chapter, "fr-only", ctx, lab))
    results["divergences"] = len(div_rows)
    results["shards"] = len(shard_files)
    with open(os.path.join(ROOT, "results", "counts.json"), "w") as f:
        json.dump(results, f, indent=1)
    import csv

    def write_csv(name, header, rows):
        with open(os.path.join(ROOT, "results", name), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)

    write_csv("faults-internal.csv", ["group", "chapter", "site", "target"], fault_rows["internal"])
    write_csv("faults-external.csv", ["group", "chapter", "site", "target"], fault_rows["external"])
    write_csv("faults-defRefs.csv", ["group", "chapter", "site", "target"], fault_rows["defRefs"])
    write_csv("duplicates.csv", ["group", "chapter", "ctx", "label"], dup_rows)
    write_csv("divergences.csv", ["kind", "chapter", "side", "ctx", "label"], div_rows)
    write_csv("table-refs.csv", ["group", "chapter", "internal", "external", "defRefs", "total"], table_rows)
    print(json.dumps(results, indent=1))
    return results


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    cache_path = os.path.join(SRC, "cache.json")
    if mode in ("parse", "all"):
        groups, excluded, notes_total = collect()
        cites = []
        for g in groups.values():
            for rec in g:
                cites.extend(rec.pop("citations", []))
        with open(os.path.join(SRC, "citations.json"), "w") as f:
            json.dump(cites, f)
        print(f"citations: {len(cites)} recorded")
        with open(cache_path, "w") as f:
            json.dump({"groups": groups, "excluded": excluded,
                       "notes": notes_total}, f)
        print(f"parsed: {sum(len(v) for v in groups.values())} records, "
              f"{len(excluded)} excluded, {notes_total} notes excluded")
    if mode in ("emit", "all"):
        data = json.load(open(cache_path))
        emit(data["groups"], data["excluded"], data["notes"])


if __name__ == "__main__":
    main()
