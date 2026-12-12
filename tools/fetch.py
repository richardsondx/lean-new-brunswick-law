#!/usr/bin/env python3
"""Fetcher: New Brunswick Acts and Regulations site -> local cache.

The official source is https://laws.gnb.ca/ (King's Printer for
New Brunswick). Each consolidated Act or regulation is one HTML
page per language:

  GET /en/titles?corpus=statutes&selection=<A-Z>
  GET /en/titles?corpus=regs&selection=<A-Z or 0-9>
      The titles index: one /en/document/cs/<chapter> link per Act
      and one /en/document/cr/<number> link per regulation, with
      the instrument's title as the link text.
  GET /en/showfulldoc/cs/<chapter>   (English full text)
  GET /fr/showfulldoc/cs/<chapter>   (French full text)
  GET /en/showfulldoc/cr/<number>, /fr/showfulldoc/cr/<number>

The two language versions of an instrument carry the same
structural element ids (se:<label>, se:<label>-ss:<n>,
se:<label>-p<n>:<letter>, se:<label>-df:<slug>), so structure is
read from the ids, not from the prose.

Usage:
  python3 tools/fetch.py enumerate   # write src-data/catalogue.json
  python3 tools/fetch.py docs        # fetch every instrument, both languages
  python3 tools/fetch.py all

Fetched pages are cached under src-data/docs/{acts,regs}/ and are
NOT committed. src-data/manifest.json records what was fetched
and when.
"""
import json, os, re, sys, time, urllib.request, urllib.error, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser

BASE = "https://laws.gnb.ca"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/120.0 Safari/537.36",
      "Accept": "text/html"}
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SRC = os.path.join(ROOT, "src-data")


def get(url, tries=4):
    # curl is used instead of urllib: the sandbox egress proxy
    # truncates urllib responses to this site (IncompleteRead),
    # while curl through the same proxy delivers the full page.
    import subprocess
    last = None
    for i in range(tries):
        try:
            out = subprocess.run(
                ["curl", "-sL", "--fail", "-A", UA["User-Agent"],
                 "--max-time", "120", url],
                capture_output=True, timeout=150)
            if out.returncode == 0 and len(out.stdout) > 500:
                return out.stdout.decode("utf-8", errors="replace")
            last = RuntimeError(f"curl rc={out.returncode} bytes={len(out.stdout)}")
        except Exception as e:
            last = e
        time.sleep(2 * (i + 1))
    raise last


class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []          # (href, text)
        self._href = None
        self._buf = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            d = dict(attrs)
            if "href" in d:
                self._href = d["href"]
                self._buf = []

    def handle_data(self, data):
        if self._href is not None:
            self._buf.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._href is not None:
            self.links.append((self._href, " ".join("".join(self._buf).split())))
            self._href = None


def enumerate_catalogue():
    entries = {}   # (kind, chapter) -> title (English)
    for corpus, kind, code in (("statutes", "acts", "cs"), ("regs", "regs", "cr")):
        sels = [chr(c) for c in range(ord("A"), ord("Z") + 1)] + \
               [str(d) for d in range(10)]
        for sel in sels:
            url = f"{BASE}/en/titles?corpus={corpus}&selection={sel}"
            try:
                html = get(url)
            except Exception as e:
                print(f"WARN titles {corpus} {sel}: {e}", file=sys.stderr)
                continue
            p = LinkParser()
            p.feed(html)
            pat = re.compile(rf"^/en/document/{code}/(.+)$")
            for href, text in p.links:
                m = pat.match(href)
                if m and text:
                    chapter = urllib.parse.unquote(m.group(1)).strip()
                    chapter = chapter.rstrip("/")
                    if chapter and (kind, chapter) not in entries:
                        entries[(kind, chapter)] = text
    # French titles from the French titles index (same pattern,
    # /fr/titres with corpus lois/reglements and lc/rc codes)
    fr_titles = {}
    for corpus, code in (("lois", "lc"), ("reglements", "rc")):
        sels = [chr(c) for c in range(ord("A"), ord("Z") + 1)] + \
               [str(d) for d in range(10)]
        for sel in sels:
            try:
                html = get(f"{BASE}/fr/titres?corpus={corpus}&selection={sel}")
            except Exception:
                continue
            p = LinkParser()
            p.feed(html)
            pat = re.compile(rf"^/fr/document/{code}/(.+)$")
            for href, text in p.links:
                m = pat.match(href)
                if m and text:
                    chapter = urllib.parse.unquote(m.group(1)).strip().rstrip("/")
                    if chapter and chapter not in fr_titles:
                        fr_titles[chapter] = text
    out = []
    for (k, c), t in sorted(entries.items()):
        e = {"kind": k, "chapter": c, "title_en": t}
        if c in fr_titles:
            e["title_fr"] = fr_titles[c]
        out.append(e)
    os.makedirs(SRC, exist_ok=True)
    with open(os.path.join(SRC, "catalogue.json"), "w") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print(f"catalogue: {len(out)} instruments")
    return out


def doc_url(kind, chapter, lang):
    code = "cs" if kind == "acts" else "cr"
    q = urllib.parse.quote(chapter, safe="")
    return f"{BASE}/{lang}/showfulldoc/{code}/{q}"


def doc_path(kind, chapter, lang):
    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", chapter)
    return os.path.join(SRC, "docs", kind, f"{safe}.{lang}.html")


def fetch_docs(catalogue):
    os.makedirs(os.path.join(SRC, "docs", "acts"), exist_ok=True)
    os.makedirs(os.path.join(SRC, "docs", "regs"), exist_ok=True)
    jobs = []
    for e in catalogue:
        for lang in ("en", "fr"):
            jobs.append((e, lang))

    def one(job):
        e, lang = job
        path = doc_path(e["kind"], e["chapter"], lang)
        if os.path.exists(path) and os.path.getsize(path) > 2000:
            return (e["kind"], e["chapter"], lang, "cached")
        try:
            html = get(doc_url(e["kind"], e["chapter"], lang))
            with open(path, "w") as f:
                f.write(html)
            return (e["kind"], e["chapter"], lang, f"ok {len(html)}")
        except Exception as ex:
            return (e["kind"], e["chapter"], lang, f"FAIL {ex}")

    results = []
    with ThreadPoolExecutor(max_workers=14) as ex:
        for i, r in enumerate(ex.map(one, jobs)):
            results.append(r)
            if i % 200 == 0:
                print(f"  {i}/{len(jobs)}", flush=True)
    fails = [r for r in results if r[3].startswith("FAIL")]
    manifest = {
        "source": BASE,
        "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "documents": len(results),
        "failures": [list(r) for r in fails],
    }
    with open(os.path.join(SRC, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=1)
    print(f"docs: {len(results)} fetched, {len(fails)} failures")
    return fails


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    cat_path = os.path.join(SRC, "catalogue.json")
    if mode in ("enumerate", "all") or not os.path.exists(cat_path):
        catalogue = enumerate_catalogue()
    else:
        catalogue = json.load(open(cat_path))
    if mode in ("docs", "all"):
        fetch_docs(catalogue)


if __name__ == "__main__":
    main()
