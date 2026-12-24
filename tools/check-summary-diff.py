"""Check a summary-only build in a fresh checkout before staging it."""
import json
import re
import subprocess
from datetime import datetime
from pathlib import Path


def previous(path):
    return subprocess.check_output(["git", "show", "HEAD:" + path])


def require(ok, path):
    if not ok:
        raise SystemExit("Unexpected summary change: " + path)


source = "tools/static-content/decks-summary.json"
old = json.loads(previous(source))
new = json.loads(Path(source).read_bytes())
parse = lambda value: datetime.fromisoformat(value.replace("Z", "+00:00"))
require(parse(new["updated"]) > parse(old["updated"]), source)
require(new["langs"].keys() == old["langs"].keys(), source)
pages = {"decks.html"} | {lang + "/decks.html" for lang in old["langs"]}
changed = set(subprocess.check_output(["git", "diff", "--name-only", "HEAD"], text=True).splitlines())
require(changed - {"sitemap.xml"} == pages | {source}, str(changed))
block = re.compile(rb"<!--STATIC-DECKS-->.*?<!--/STATIC-DECKS-->", re.S)
for path in pages:
    before, after = previous(path), Path(path).read_bytes()
    require(block.subn(b"", before) == block.subn(b"", after)
            and len(block.findall(after)) == 1 and b"NaN" not in block.search(after)[0], path)
    for href in re.findall(rb'href="(/cards/[^"]+)"', block.search(after)[0]):
        require(Path(href.decode()[1:]).is_file(), path)

if "sitemap.xml" in changed:
    sitemap = "sitemap.xml"
    before, after = previous(sitemap), Path(sitemap).read_bytes()
    dates = re.compile(rb"<lastmod>\d{4}-\d{2}-\d{2}</lastmod>")
    require(dates.sub(b"", before) == dates.sub(b"", after), sitemap)
    for a, b in zip(before.split(b"<url>"), after.split(b"<url>")):
        if a != b:
            url = re.search(rb"<loc>https://crdeckbuilders\.com/([^<]+)</loc>", b)
            require(url and url[1].decode() in pages, sitemap)
print("Checked summary-only changes:", len(pages))
