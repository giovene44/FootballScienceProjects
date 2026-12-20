"""Download the StatsBomb open data used by this project.

    python download_data.py

It saves the match list and the event files of the Bundesliga 2023/24
(Bayer Leverkusen's season, 34 matches, about 110 MB) into ../data/statsbomb/.
Files that are already there are skipped, so it is safe to run again.
"""
import json
import urllib.request
from pathlib import Path

BASE = "https://raw.githubusercontent.com/statsbomb/open-data/master/data"
COMPETITION, SEASON = 9, 281          # 1. Bundesliga, 2023/2024
TARGET = Path(__file__).resolve().parent.parent / "data" / "statsbomb"


def fetch(url, path):
    if path.exists() and path.stat().st_size > 100:
        return False
    urllib.request.urlretrieve(url, path)
    return True


def main():
    (TARGET / "events").mkdir(parents=True, exist_ok=True)
    matches_file = TARGET / "matches.json"
    fetch(f"{BASE}/matches/{COMPETITION}/{SEASON}.json", matches_file)
    matches = json.loads(matches_file.read_text(encoding="utf-8"))
    for i, match in enumerate(matches, start=1):
        match_id = match["match_id"]
        new = fetch(f"{BASE}/events/{match_id}.json", TARGET / "events" / f"{match_id}.json")
        print(f"{i}/{len(matches)} match {match_id}", "downloaded" if new else "already there", flush=True)
    print("done:", len(matches), "matches in", TARGET)


if __name__ == "__main__":
    main()
