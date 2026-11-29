"""NEXT-LAUNCH-02 (open item 1 closed): the reviewer's name, "Pandit Shastri" (given name not
supplied), through superseding records; the originals and every reviewed rule are unchanged."""

import re
import subprocess
from pathlib import Path

import pytest

from astrologer.application.review_types import INDEPENDENT_REVIEW, review_label
from astrologer.knowledge.admit02_pack_v1 import ACTIVE_PRODUCTION_RELEASE, ADMIT02_REVIEWER
from astrologer.knowledge.career_part0_pack_v1 import EXPERT_REVIEWER
from astrologer.knowledge.reviewer_identity import (
    REVIEWER_GIVEN_NAME,
    REVIEWER_NAME,
    SUPERSEDING_RECORDS,
    reviewer_record_line,
)

ROOT = Path(__file__).resolve().parents[3]


def test_recorded_name_and_label() -> None:
    assert REVIEWER_NAME == "Pandit Shastri"
    assert REVIEWER_GIVEN_NAME is None
    assert INDEPENDENT_REVIEW == "Independent reviewer (Pandit Shastri, Acharya)"
    assert reviewer_record_line() == (
        "Pandit Shastri (given name not supplied), Acharya; name confirmed by the project "
        "owner on 2026-11-29"
    )


def test_released_review_records_are_not_edited() -> None:
    # Released manifests are frozen: the code records keep their released reviewer strings.
    assert EXPERT_REVIEWER == "Pandit ji"
    assert ADMIT02_REVIEWER == "Pandit ji (full name pending)"


def test_released_records_show_the_recorded_name() -> None:
    reviews = [item.review for item in ACTIVE_PRODUCTION_RELEASE.registry.interpretations]
    expert = [
        review for review in reviews if review.reviewer in {EXPERT_REVIEWER, ADMIT02_REVIEWER}
    ]
    assert {review.reviewer for review in expert} == {EXPERT_REVIEWER, ADMIT02_REVIEWER}
    assert {review_label(review) for review in expert} == {
        "Independent reviewer (Pandit Shastri, Acharya)"
    }


@pytest.mark.parametrize(("original", "superseding"), sorted(SUPERSEDING_RECORDS.items()))
def test_each_superseding_record_cites_the_original_and_changes_only_the_name(
    original: str, superseding: str
) -> None:
    old = (ROOT / original).read_text(encoding="utf-8")
    new = (ROOT / superseding).read_text(encoding="utf-8")
    old_id = Path(original).stem
    assert f"`{old_id}`" in new and original in new
    assert "That record is not edited." in new
    assert "**Pandit Shastri** (given name not supplied)" in new
    assert "The reviewer's name only." in new
    # The original still carries its pending name: it was not edited.
    assert re.search(r"Pandit ji|full name pending", old)
    tracked = subprocess.run(
        ["git", "diff", "--quiet", "HEAD", "--", original], cwd=ROOT, check=False
    )
    assert tracked.returncode == 0, f"{original} was edited"


def test_seven_records_cover_the_part0_records_the_admit02_record_and_calc03() -> None:
    assert len(SUPERSEDING_RECORDS) == 7
    assert "docs/validation/CALC-03-expert-check.md" in SUPERSEDING_RECORDS
    assert all((ROOT / path).is_file() for path in SUPERSEDING_RECORDS.values())


def test_review_pack_names_the_reviewer() -> None:
    pack = (ROOT / "research" / "final-review" / "review-pack.md").read_text(encoding="utf-8")
    assert "Reviewer on record: Pandit Shastri (given name not supplied), Acharya" in pack


def test_no_user_visible_text_names_the_reviewer_as_pending() -> None:
    web = ROOT / "apps" / "web" / "src"
    sources = [
        path
        for path in web.rglob("*")
        if path.suffix in {".ts", ".tsx"} and ".test." not in path.name
    ]
    offending = [str(path) for path in sources if "Pandit ji" in path.read_text(encoding="utf-8")]
    assert offending == []
