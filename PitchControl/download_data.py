"""Download the SkillCorner open data used by this project.

    python download_data.py            # all 20 matches, about 2 GB
    python download_data.py 1874553    # one match, about 100 MB

Files go to ../data/skillcorner/<match id>/, which is where the notebook looks.
The tracking files are stored with Git LFS on GitHub, so they come from the
"media" address and not from the normal raw address.
"""
import json
import sys
import urllib.request
from pathlib import Path

REPO = "SkillCorner/opendata"
RAW = f"https://raw.githubusercontent.com/{REPO}/master/data"
MEDIA = f"https://media.githubusercontent.com/media/{REPO}/master/data"
TARGET = Path(__file__).resolve().parent.parent / "data" / "skillcorner"


def fetch(url, path):
    if path.exists() and path.stat().st_size > 1000:
        print("have", path.name)
        return
    print("get ", path.name, flush=True)
    urllib.request.urlretrieve(url, path)


def main(wanted):
    with urllib.request.urlopen(f"{RAW}/matches.json") as handle:
        ids = [m["id"] for m in json.load(handle)]
    if wanted:
        ids = [i for i in ids if str(i) in wanted]
    for match_id in ids:
        folder = TARGET / str(match_id)
        folder.mkdir(parents=True, exist_ok=True)
        base = f"{match_id}/{match_id}"
        fetch(f"{RAW}/matches/{base}_match.json", folder / f"{match_id}_match.json")
        fetch(f"{RAW}/matches/{base}_dynamic_events.csv", folder / f"{match_id}_dynamic_events.csv")
        fetch(f"{MEDIA}/matches/{base}_tracking_extrapolated.jsonl", folder / f"{match_id}_tracking_extrapolated.jsonl")
    print("done:", len(ids), "matches in", TARGET)


if __name__ == "__main__":
    main(set(sys.argv[1:]))
