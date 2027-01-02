#!/usr/bin/env python3
"""Rebuild sitemap.xml and llms.txt from the pages in this repo.

Run from the repo root after adding or editing any page:
    python3 tools/build_index.py
Episode pages are read from episodes/*/index.html (title, meta description,
uploadDate). Pages changed in git since the last commit get today's lastmod.
"""
import datetime, glob, html as H, re, subprocess

SITE = "https://thelastmileletter.com/"

# Keep video structured data valid (see tools/fix_video_schema.py).
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fix_video_schema
for _f in sorted(glob.glob("episodes/*/index.html")):
    fix_video_schema.fix_file(_f)
today = datetime.date.today().isoformat()


def git_date(path):
    out = subprocess.run(["git", "log", "-1", "--format=%cs", "--", path],
                         capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain", "--", path],
                           capture_output=True, text=True).stdout.strip()
    return today if dirty or not out else out


eps = []
for f in glob.glob("episodes/*/index.html"):
    s = open(f).read()
    t = H.unescape(re.findall(r"<title>(.*?)</title>", s, re.S)[0]).replace(" | The Last Mile Letter", "").strip()
    d = H.unescape((re.findall(r'name="description" content="([^"]*)', s) or [""])[0])
    dp = (re.findall(r'"uploadDate"\s*:\s*"([0-9-]{10})', s) or re.findall(r'"datePublished"\s*:\s*"([0-9-]{10})', s) or [""])[0]
    eps.append((f.replace("index.html", ""), t, d, dp, git_date(f)))
eps.sort(key=lambda e: e[3], reverse=True)

pages = [("", "index.html"), ("episodes/", "episodes/index.html"), ("work-with-tobe/", "work-with-tobe/index.html"),
         ("bead-owners-rep/", "bead-owners-rep/index.html")]
urls = [(u, git_date(p)) for u, p in pages] + [(e[0], e[4]) for e in eps] + \
       [("privacy.html", git_date("privacy.html")), ("terms.html", git_date("terms.html"))]
xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
xml += "".join(f"  <url><loc>{SITE}{u}</loc><lastmod>{d}</lastmod></url>\n" for u, d in urls) + "</urlset>\n"
open("sitemap.xml", "w").write(xml)

head = open("tools/llms_header.md").read().rstrip() + "\n\n## Episodes (newest first; each page has chapters, full transcript and sources)\n\n"
body = "".join(f"- [{t}]({SITE}{u}){' (' + dp + ')' if dp else ''}: {d}\n" for u, t, d, dp, _ in eps)
tail = "\n" + open("tools/llms_footer.md").read().rstrip() + "\n"
open("llms.txt", "w").write(head + body + tail)
print(f"sitemap: {len(urls)} urls, llms.txt: {len(eps)} episodes")
