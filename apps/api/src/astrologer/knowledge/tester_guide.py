"""The printable tester guide for Pandit Shastri (NEXT-V170).

The guide is written by hand in ``docs/review/TESTER-GUIDE.md`` (Hindi, then English); this module
only prints it, in large type, with each ``---`` starting a new page:

    uv run python -m astrologer.knowledge.tester_guide --pdf PATH [--pdf PATH ...]
"""

import argparse
import shutil
import tempfile
from collections.abc import Sequence
from pathlib import Path
from typing import Final

from astrologer.knowledge.review_pack import export_pdf, find_repository_root, markdown_to_html

GUIDE_RELATIVE_PATH: Final = Path("docs/review/TESTER-GUIDE.md")
_STYLE: Final = (
    "body{max-width:none;margin:0;font-size:14pt;line-height:1.45}"
    "h1{font-size:23pt;margin:0 0 .4rem;padding-top:.5rem}"
    "h2{font-size:17pt;margin:1rem 0 .3rem;break-after:avoid}"
    "p{margin:.4rem 0}ul{margin:.3rem 0;padding-left:1.3rem}li{margin:.25rem 0;break-inside:avoid}"
    "table{width:100%;font-size:13.5pt}td,th{padding:.25rem .6rem;text-align:left}"
    "td:nth-child(n+2),th:nth-child(n+2){text-align:center;width:4.5rem}"
    "td:nth-child(n+2){font-size:19pt;line-height:1}"
    "hr{break-after:page;border:0;margin:0;height:0}blockquote{break-inside:avoid}"
    "@page{size:A4;margin:14mm 16mm}"
)


def guide_html(markdown: str) -> str:
    page = markdown_to_html(markdown, "AstroAtul tester guide")
    return page.replace("</style>", _STYLE + "</style>", 1)


def write_pdfs(markdown: str, targets: Sequence[Path]) -> None:
    with tempfile.TemporaryDirectory() as folder:
        html_path = Path(folder) / "tester-guide.html"
        html_path.write_text(guide_html(markdown), encoding="utf-8")
        printed = Path(folder) / "tester-guide.pdf"
        export_pdf(html_path, printed)
        for target in targets:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(printed, target)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Print the tester guide in large type.")
    parser.add_argument("--pdf", type=Path, action="append", required=True, help="repeatable")
    args = parser.parse_args(argv)
    guide = find_repository_root(Path.cwd()) / GUIDE_RELATIVE_PATH
    write_pdfs(guide.read_text(encoding="utf-8"), args.pdf)
    for target in args.pdf:
        print(f"wrote {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
