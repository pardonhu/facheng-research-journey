"""Check a proposed paper against the public reading index before new reading.

Exit 0: no indexed DOI/title match. Exit 1: already indexed; read as a revisit.
This checks collection history, not research novelty or publication metadata.
"""
import argparse
import json
import re
import unicodedata
from pathlib import Path


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--doi", required=True)
    parser.add_argument("--title", default="")
    args = parser.parse_args()
    doi = args.doi.strip().removeprefix("https://doi.org/").lower()
    if not re.fullmatch(r"10\.\d{4,9}/\S+", doi):
        parser.error("Provide a DOI such as 10.1145/3636534.3690688")
    title = normalize(args.title)
    index = Path(__file__).resolve().parents[1] / "README.md"
    matches = []
    for number, line in enumerate(index.read_text(encoding="utf-8").splitlines(), 1):
        dois = [item.rstrip(".,;") for item in re.findall(r"10\.\d{4,9}/[^\s)\]>]+", line.lower())]
        if doi in dois or (title and title in normalize(line)):
            matches.append({"line": number, "entry": line})
    print(json.dumps({"doi": doi, "already_indexed": bool(matches),
                      "matches": matches}, ensure_ascii=True, indent=2))
    raise SystemExit(1 if matches else 0)


if __name__ == "__main__":
    main()
