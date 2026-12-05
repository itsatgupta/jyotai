"""NEXT-ASTRO-VIEW-01: the judge-vs-owner check on the 20 sample views.

Reads the owner's ticks in ``docs/review/astro-view-samples.md``: for each sample, "No defect" or
"Defect the judge missed" (with the sentence and what is wrong after ``Defect:``).  Every sample
was accepted by the judge, so each defect the owner marks is one the judge missed.  Prints the
count, the samples concerned and the owner's notes, and what is still unticked.

    cd apps/api && uv run python tests/astro_view_owner_check.py \
        ../../docs/review/astro-view-samples.md
"""

import argparse
import json
import re
import sys
from pathlib import Path

_SAMPLE = re.compile(r"^## Sample (?P<n>\d+): (?P<title>.+)$", re.M)
_TICK = re.compile(r"^- \[[xX]\] (?P<choice>.+?)\s*$", re.M)
_DEFECT = re.compile(r"^Defect:[ \t]*(?P<text>.*)$", re.M)


def check(sheet: str) -> dict[str, object]:
    matches = list(_SAMPLE.finditer(sheet))
    clean: list[int] = []
    missed: list[dict[str, object]] = []
    open_: list[int] = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(sheet)
        block = sheet[match.end() : end]
        number = int(match.group("n"))
        ticks = [tick.group("choice") for tick in _TICK.finditer(block)]
        if ticks == ["No defect"]:
            clean.append(number)
        elif ticks == ["Defect the judge missed"]:
            note = _DEFECT.search(block)
            missed.append(
                {
                    "sample": number,
                    "title": match.group("title"),
                    "defect": note.group("text").strip() if note else "",
                }
            )
        else:
            open_.append(number)
    return {
        "samples": len(matches),
        "no_defect": len(clean),
        "defects_the_judge_missed": len(missed),
        "judge_missed": missed,
        "unticked_or_ambiguous": open_,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("sheet", type=Path)
    args = parser.parse_args()
    result = check(args.sheet.read_text())
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
