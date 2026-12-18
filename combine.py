"""Download EPGShare guide files and keep only the channels listed in channels.txt -> guide.xml.gz"""
import gzip
import html
import re
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
URL = "https://epgshare01.online/epgshare01/epg_ripper_{}.xml.gz"
CHANNEL = re.compile(r'<channel id="([^"]+)".*?</channel>', re.S)
PROGRAMME = re.compile(r'<programme [^>]*?channel="([^"]+)".*?</programme>', re.S)


def fetch(source, local):
    path = Path(local) / f"{source}.xml.gz" if local else None
    if path and path.exists():
        data = path.read_bytes()
    else:
        request = urllib.request.Request(URL.format(source), headers={"User-Agent": "tv-guide-combiner"})
        with urllib.request.urlopen(request, timeout=300) as response:
            data = response.read()
    return gzip.decompress(data).decode("utf-8", errors="replace")


def main(local=None):
    wanted = defaultdict(set)
    for line in (HERE / "channels.txt").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            source, channel = line.split(" ", 1)
            wanted[source].add(channel.strip())
    channels, programmes, found = [], [], set()
    for source, ids in sorted(wanted.items()):
        text = fetch(source, local)
        for match in CHANNEL.finditer(text):
            if html.unescape(match.group(1)) in ids:
                channels.append(match.group(0))
        for match in PROGRAMME.finditer(text):
            channel = html.unescape(match.group(1))
            if channel in ids:
                programmes.append(match.group(0))
                found.add(channel)
        print(f"{source}: {len(ids & found)} of {len(ids)} channels have listings")
    total = sum(len(ids) for ids in wanted.values())
    if len(found) < total * 0.8:
        sys.exit(f"Only {len(found)} of {total} channels have listings; keeping the previous guide.")
    body = '<?xml version="1.0" encoding="UTF-8"?>\n<tv generator-info-name="tv-guide">\n'
    body += "\n".join(channels + programmes) + "\n</tv>\n"
    (HERE / "guide.xml.gz").write_bytes(gzip.compress(body.encode("utf-8"), mtime=0))
    print(f"guide.xml.gz: {len(channels)} channels, {len(programmes)} programmes")


if __name__ == "__main__":
    main(*sys.argv[1:2])
