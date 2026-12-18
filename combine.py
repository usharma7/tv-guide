"""Download EPGShare guide files and keep only the channels listed in channels.txt -> guide.xml.gz"""
import gzip
import html
import re
import sys
import urllib.request
from datetime import datetime, timedelta
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
URL = "https://epgshare01.online/epgshare01/epg_ripper_{}.xml.gz"
CHANNEL = re.compile(r'<channel id="([^"]+)".*?</channel>', re.S)
TIME = re.compile(r'(start|stop)="(\d{14})')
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
    wanted, shifted = defaultdict(set), defaultdict(list)
    for line in (HERE / "channels.txt").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            source, channel, *shift = line.split()
            wanted[source].add(channel)
            if shift:  # "+3 NEW.ID": the same listings 3 hours later, for a West Coast feed
                shifted[channel].append((int(shift[0]), shift[1]))
    channels, programmes, found = [], [], set()
    for source, ids in sorted(wanted.items()):
        text = fetch(source, local)
        for match in CHANNEL.finditer(text):
            channel = html.unescape(match.group(1))
            if channel in ids:
                channels.append(match.group(0))
                for hours, new_id in shifted[channel]:
                    channels.append(match.group(0).replace(match.group(1), html.escape(new_id), 1))
        for match in PROGRAMME.finditer(text):
            channel = html.unescape(match.group(1))
            if channel in ids:
                programmes.append(match.group(0))
                found.add(channel)
                for hours, new_id in shifted[channel]:
                    later = TIME.sub(lambda t: f'{t.group(1)}="{(datetime.strptime(t.group(2), "%Y%m%d%H%M%S") + timedelta(hours=hours)):%Y%m%d%H%M%S}', match.group(0))
                    programmes.append(later.replace(f'channel="{match.group(1)}"', f'channel="{html.escape(new_id)}"', 1))
        print(f"{source}: {len(ids & found)} of {len(ids)} channels have listings", flush=True)
        del text
    total = sum(len(ids) for ids in wanted.values())
    if len(found) < total * 0.8:
        sys.exit(f"Only {len(found)} of {total} channels have listings; keeping the previous guide.")
    body = '<?xml version="1.0" encoding="UTF-8"?>\n<tv generator-info-name="tv-guide">\n'
    body += "\n".join(channels + programmes) + "\n</tv>\n"
    (HERE / "guide.xml.gz").write_bytes(gzip.compress(body.encode("utf-8"), mtime=0))
    print(f"guide.xml.gz: {len(channels)} channels, {len(programmes)} programmes")


if __name__ == "__main__":
    main(*sys.argv[1:2])
