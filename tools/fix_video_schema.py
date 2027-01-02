#!/usr/bin/env python3
"""Keep video structured data valid for Google.

Each episode page carries a full VideoObject and an Article. If the Article's
"video" property holds its own partial VideoObject (name + embedUrl only),
Google reads it as a second video and flags missing thumbnailUrl, uploadDate
and description. This script gives the full VideoObject an @id and makes the
Article point to it, and fills any VideoObject that still lacks those fields
from the page's full one. Safe to run repeatedly; build_index.py runs it.
"""
import glob, json, re

SITE = "https://thelastmileletter.com/"
PAT = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)
REQUIRED = ("name", "description", "thumbnailUrl", "uploadDate")


def dump(obj, original):
    if "\n" in original.strip():
        return "\n" + json.dumps(obj, ensure_ascii=False, indent=2) + "\n"
    return json.dumps(obj, ensure_ascii=False)


def fix_file(path):
    html = open(path, encoding="utf-8").read()
    blocks = [(m, json.loads(m.group(2))) for m in PAT.finditer(html)]
    full = next((o for _, o in blocks if isinstance(o, dict) and o.get("@type") == "VideoObject"
                 and all(o.get(k) for k in REQUIRED)), None)
    if not full:
        return 0
    slug = path.replace("index.html", "")
    vid_id = full.get("@id") or f"{SITE}{slug}#video"
    changed = 0
    out, last = [], 0
    for m, o in blocks:
        before = json.dumps(o, sort_keys=True)
        if o is full:
            o["@id"] = vid_id
        elif isinstance(o, dict) and isinstance(o.get("video"), dict) and o["video"].get("@type") == "VideoObject":
            o["video"] = {"@id": vid_id}
        elif isinstance(o, dict) and o.get("@type") == "VideoObject":
            for k in REQUIRED + ("embedUrl", "contentUrl"):
                if not o.get(k) and full.get(k):
                    o[k] = full[k]
        if json.dumps(o, sort_keys=True) != before:
            changed += 1
        out.append(html[last:m.start(2)])
        out.append(dump(o, m.group(2)) if json.dumps(o, sort_keys=True) != before else m.group(2))
        last = m.end(2)
    out.append(html[last:])
    if changed:
        open(path, "w", encoding="utf-8").write("".join(out))
    return changed


if __name__ == "__main__":
    total = 0
    for f in sorted(glob.glob("episodes/*/index.html")):
        n = fix_file(f)
        if n:
            print("fixed", f, n)
        total += n
    print("blocks changed:", total)
