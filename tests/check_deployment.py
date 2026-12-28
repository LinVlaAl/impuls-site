#!/usr/bin/env python3
"""Compare a deployed page with a freshly built local release. No writes to server."""
from pathlib import Path
from urllib.request import Request, urlopen
import argparse, hashlib, json, time
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--url', default='https://linvlaal.github.io/impuls-site/')
args = parser.parse_args()
local = (Path(__file__).resolve().parents[1] / 'index.html').read_bytes()
url = args.url + ('&' if '?' in args.url else '?') + 'release_check=' + str(time.time_ns())
with urlopen(Request(url, headers={'Cache-Control': 'no-cache'}), timeout=45) as response:
    remote = response.read()
    status = response.status
result = {
    'url': args.url,
    'http_status': status,
    'local_sha256': hashlib.sha256(local).hexdigest(),
    'deployed_sha256': hashlib.sha256(remote).hexdigest(),
    'matches_build': local == remote,
    'survey_draft_present': b'surveyDraftStatus' in remote,
}
print(json.dumps(result, ensure_ascii=False, indent=2))
raise SystemExit(0 if result['matches_build'] and result['survey_draft_present'] else 1)
