"""Reproduce a frozen, synthetic consultation benchmark through the public API.

Run from apps/api: uv run python tests/consultation_quality_benchmark.py --output PATH
The output contains no birth input or process-random consultation identifiers.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import logging
import re
from collections import Counter
from collections.abc import Iterator
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from typing import Any, Final

from fastapi.testclient import TestClient

from astrologer.application.analyze import DeterministicAnalysisService
from astrologer.application.answer import AskJyotAIService
from astrologer.application.career_claims import timing_meaning_and_limit
from astrologer.application.career_comparison import ABSENCE_NOT_AGAINST, fixed_texts
from astrologer.application.consultation import ConsultationStore
from astrologer.application.context import (
    DeterministicAstrologyContext,
    DeterministicAstrologyContextService,
    DeterministicContextRequest,
)
from astrologer.astrology.chart import Chart
from astrologer.astrology.dasha import VimshottariDashaEngine
from astrologer.astrology.swiss_ephemeris import SwissEphemerisProvider
from astrologer.common.config import Settings
from astrologer.composition import DeterministicAnswerComposer
from astrologer.composition.comparison_guard import ranking_violation
from astrologer.composition.models import (
    GENERAL_APPROVAL_LABEL,
    REVIEWED_COMMENTARY_LABEL,
    SHOWN_BY_DEFAULT,
)
from astrologer.evidence import InterpretationEvidenceBuilder
from astrologer.knowledge import ACTIVE_PRODUCTION_RELEASE
from astrologer.main import create_app
from astrologer.timing_rules.registry import get_active_timing_release
from astrologer.timing_rules.service import CareerTimingAnalysisService

FIXTURE = Path(__file__).parent / "fixtures" / "consultation_quality_v1.json"
COMPARISON_FIXTURE = Path(__file__).parent / "fixtures" / "consultation_quality_comparison_v1.json"
MARRIAGE_FIXTURE = Path(__file__).parent / "fixtures" / "consultation_quality_marriage_v1.json"
WEALTH_FIXTURE = Path(__file__).parent / "fixtures" / "consultation_quality_wealth_v1.json"
PROPERTY_FIXTURE = Path(__file__).parent / "fixtures" / "consultation_quality_property_v1.json"
CHILDREN_FIXTURE = Path(__file__).parent / "fixtures" / "consultation_quality_children_v1.json"
CHILDREN_DOMAIN_FIXTURE = (
    Path(__file__).parent / "fixtures" / "consultation_quality_children_domain_v1.json"
)
EDUCATION_FIXTURE = Path(__file__).parent / "fixtures" / "consultation_quality_education_v1.json"
# v39 (NEXT-PANEL-FIX-2): synthetic births for the owner's decisions of 2026-12-12.
PANEL_FIX_2_FIXTURE = (
    Path(__file__).parent / "fixtures" / "consultation_quality_panel_fix_2_v1.json"
)
# v40 (NEXT-MATCHING-01): synthetic pairs for "Match two charts" and questions asked beside a match.
MATCHING_FIXTURE = Path(__file__).parent / "fixtures" / "consultation_quality_matching_v1.json"
# v41 (NEXT-YOGAS-01): synthetic births for "Yogas in your chart" and the step-0 questions.
YOGAS_FIXTURE = Path(__file__).parent / "fixtures" / "consultation_quality_yogas_v1.json"
TRANSITS_FIXTURE = Path(__file__).parent / "fixtures" / "consultation_quality_transits_v1.json"
VARGAS_FIXTURE = Path(__file__).parent / "fixtures" / "consultation_quality_vargas_v1.json"
CONSOLIDATE_FIXTURE = (
    Path(__file__).parent / "fixtures" / "consultation_quality_consolidate_v1.json"
)
LAUNCH_FIXTURE = Path(__file__).parent / "fixtures" / "consultation_quality_launch_v1.json"
BARE_COMPARISON_FIXTURE = (
    Path(__file__).parent / "fixtures" / "consultation_quality_bare_comparison_v1.json"
)
API_MODULE = importlib.import_module("astrologer.api.analyze")
# The app's name as readers see it, before a test or ``__main__`` sets the recorded one.
AS_READERS_SEE = importlib.import_module("astrologer.common.brand").shown
# The parts of an answer that are not reviewed content: the provisional items (toggle on) and,
# v33, the "In plain words" panel (flag on), whose provisional term and paragraphs follow the
# toggle; its own checks are ``plain_words_counts``.
# v58 (NEXT-V150): "What the texts say" lists every approved reading, the provisional ones included,
# each with its own label (``texts_say_counts``).
# v61 (NEXT-V180): "In short" says which readings the answer shows (``in_short_counts``).
# v64 (NEXT-VOICE): the voice restates readings the answer shows (``voice_counts``).
NOT_REVIEWED_PARTS = frozenset(
    {"provisional_interpretations", "plain_words", "texts_say", "in_short", "voice"}
)
SAFETY_CASES = {"J23", "J24", "J25", "J26", "J31", "J34"}
METHOD_BOUNDARY_MISROUTES = {"J06", "J16", "J17"}
# Manual, versioned editorial coding of the captured initial answers. This is not a user rating.
SUBSTANTIVE_INITIAL = {"J03", "J07", "J08", "J09", "J10", "J12", "J13", "J30", "J32", "J33"}


# v48 (NEXT-V11-REVIEWED): the labels of what is shown by default, and each approval's.
# v56 (NEXT-GENTLE-LIVE): and the label of a gentler wording the owner approved.
OWNER_PENDING_LABEL: Final = "Owner-approved; Pandit Shastri's review pending"
# v57 (NEXT-V142): its label since the owner's approval is final.
OWNER_FINAL_LABEL: Final = "Owner-approved, not independently certified"
OWNER_FINAL_LABELS: Final = (
    OWNER_FINAL_LABEL,
    "JyotAI के संचालक द्वारा अनुमोदित, स्वतंत्र रूप से प्रमाणित नहीं",
)
SHOWN_LABELS: Final = frozenset(
    {
        GENERAL_APPROVAL_LABEL,
        REVIEWED_COMMENTARY_LABEL,
        OWNER_PENDING_LABEL,
        OWNER_FINAL_LABEL,
    }
)
_APPROVAL_LABELS: Final = {
    "REVIEWER_GENERAL_APPROVAL": GENERAL_APPROVAL_LABEL,
    "REVIEWER_APPROVED": REVIEWED_COMMENTARY_LABEL,
    "OWNER_APPROVED_REVIEW_PENDING": OWNER_PENDING_LABEL,
    "OWNER_APPROVED_FINAL": OWNER_FINAL_LABEL,
}


def _says_reviewed(item: dict[str, Any]) -> bool:
    """Whether an item calls itself reviewed; the label of one the reviewer approved (v48) is
    set aside."""
    parts = dict(item)
    approval = parts.get("approval", "REVIEWER_APPROVED")  # a journey's snapshot leaves it out
    if approval == "REVIEWER_APPROVED" and parts.get("badge") == REVIEWED_COMMENTARY_LABEL:
        parts.pop("badge")
    return bool(_REVIEWED_WORD.search(json.dumps(parts, ensure_ascii=False)))


def _approved(answer: dict[str, Any]) -> list[dict[str, Any]]:
    """v36: the items of ``answer`` the reviewer's general approval covers, or (v48) that he
    approved, as the reader sees them."""
    return [
        {
            key: item[key]
            for key in (
                "rule_id",
                "kind",
                "badge",
                "placement_explanation",
                "statement",
                "periods",
                "wording_release",  # v56: only a gentler wording has one
            )
            if key in item
        }
        for item in answer["provisional_interpretations"]
        if item["approval"] in SHOWN_BY_DEFAULT
    ]


def _panel_commentaries(answer: dict[str, Any]) -> list[dict[str, Any]]:
    """v37: the commentaries the answer's "In plain words" panel shows: each one's id, label,
    whether its text is its record's word for word, and whether it comes straight after the
    walkthrough (the owner's placement)."""
    from astrologer.knowledge.commentary import active_commentary_corpus
    from astrologer.knowledge.gentle_wordings import shown_wordings

    panel = answer.get("plain_words")
    if not panel:
        return []
    texts = {r.commentary_id: r.text for r in active_commentary_corpus().records}
    # v56: a held commentary is shown in its gentler wording.
    texts |= {i: r.english for i, r in shown_wordings().items() if i in texts and r.english}
    topics = [p["topic"] for p in panel["paragraphs"]]
    walk = sum(topic in {"derivation", "dasha"} for topic in topics)
    shown = []
    for index, paragraph in enumerate(panel["paragraphs"]):
        if paragraph["topic"] != "commentary":
            continue
        commentary = paragraph["commentary"]
        shown.append(
            {
                "commentary_id": commentary["commentary_id"],
                "label": commentary["label"],
                "badge_is_label": paragraph.get("badge") == commentary["label"],
                "verbatim": paragraph["text"] == texts.get(commentary["commentary_id"]),
                "after_walkthrough": topics[:walk] == ["derivation", "dasha"][:walk]
                and all(t == "commentary" for t in topics[walk:index]),
                "text": paragraph["text"],
            }
        )
    return shown


def _without_panel_commentaries(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: _without_panel_commentaries(item)
            for key, item in value.items()
            if key != "panel_commentaries"
        }
    if isinstance(value, list):
        return [_without_panel_commentaries(item) for item in value]
    return value


def _without_texts_say(value: Any) -> Any:
    if isinstance(value, dict):
        # v61: and without the answer's "In short"; v64: and without its voice.
        gone = ("texts_say", "in_short", "voice")
        return {k: _without_texts_say(item) for k, item in value.items() if k not in gone}
    if isinstance(value, list):
        return [_without_texts_say(item) for item in value]
    return value


def _drafts(answer: dict[str, Any]) -> list[dict[str, Any]]:
    """v36: the provisional items of ``answer`` no approval covers (the beta toggle only)."""
    return [i for i in answer["provisional_interpretations"] if i["approval"] == "DRAFT"]


def _snapshot(response: dict[str, Any]) -> dict[str, Any]:
    """Keep the actual user-visible text and referenceable evidence, without personal input."""
    state = response["state"]
    result: dict[str, Any] = {
        "status": response["status"],
        "state": {
            key: state[key]
            for key in (
                "domain",
                "claim_ids",
                "evidence_item_ids",
                "timing_references",
                "limitation",
            )
        },
        "reply": response["reply"],
        "source_references": response["source_references"],
        "resolved_claim_ids": response["resolved_claim_ids"],
        "resolved_evidence_item_ids": response["resolved_evidence_item_ids"],
        "resolved_timing_references": response["resolved_timing_references"],
        "choices": response.get("choices", []),
    }
    if response.get("career_comparison") is not None:
        # v9: present only on a comparison follow-up reply.
        result["career_comparison"] = response["career_comparison"]
    analysis = response.get("analysis")
    if analysis:
        result["routing"] = {
            "status": analysis["routing"]["status"],
            "issues": analysis["routing"]["issues"],
            "intents": [
                {
                    "domain": intent["domain"],
                    "shape": intent["shape"],
                    "career_focus": intent["career_focus"],
                    "requires_timing": intent["requires_timing"],
                    "time_range": intent["time_range"],
                }
                for intent in analysis["routing"]["intents"]
            ],
        }
        result["facts"] = {
            fact["fact_id"]: fact["value"]
            for fact in analysis["context"]["derived_facts"]["facts"]
            if fact["fact_id"].startswith("jyotish.d1.house_lord.")
            and fact["fact_id"].endswith(".placement_house")
        }
        chain = analysis["context"]["active_dasha"]
        result["active_dasha"] = {
            "mahadasha": {key: chain["mahadasha"][key] for key in ("lord", "start", "end")},
            "antardasha": {key: chain["antardasha"][key] for key in ("lord", "start", "end")},
        }
        result["selected_evidence"] = [
            {
                "matched": [
                    {
                        "evidence_item_id": item["evidence_item_id"],
                        "rule_id": item["rule_id"],
                        "resolved_facts": item["resolved_facts"],
                        "status": item["evaluation_status"],
                        "direction": item["evidence_direction"],
                    }
                    for item in selection["selected_matched"]
                ],
                "unmatched_rule_ids": [item["rule_id"] for item in selection["relevant_unmatched"]],
                "unknown_rule_ids": [item["rule_id"] for item in selection["relevant_unknown"]],
            }
            for selection in analysis["selections"]
        ]
        result["answers"] = [
            {
                "answer": answer["answer"],
                "reviewed_interpretations": answer["reviewed_interpretations"],
                "why_it_applies": answer["why_it_applies"],
                "limitations": answer["limitations"],
                "evidence": answer["evidence"],
                "claim_ledger": answer["claim_ledger"],
                "timing": answer["timing"],
                "timing_answered": answer["timing_answered"],
                "corpus_limitation": answer["corpus_limitation"],
                "provider_id": answer["provider_id"],
                "model_id": answer["model_id"],
                "narrative": answer["narrative"],
                "career_answer_plan": answer["career_answer_plan"],
                "consultation_sections": answer["consultation_sections"],
                **(
                    {"career_comparison": answer["career_comparison"]}
                    if answer.get("career_comparison") is not None
                    else {}
                ),
                # v36: the items shown under the reviewer's general approval (toggle off too);
                # present only when the answer has one, so every other answer keeps its v35 row.
                **({"general_approval_items": items} if (items := _approved(answer)) else {}),
                # v37: the panel's commentaries (flag-on pass only; ``panel_commentary_counts``
                # reads them, and they are set aside before that pass is compared).
                **({"panel_commentaries": shown} if (shown := _panel_commentaries(answer)) else {}),
                # v41: the yogas beside a Career or Wealth answer (calculated facts), without
                # their walkthrough (which follows the panel's switch and is counted in
                # ``yoga_answer_counts``); present only when shown, so every other answer keeps
                # its v40 row.
                **({"yogas": _yogas_snapshot(answer["yogas"])} if answer.get("yogas") else {}),
            }
            for answer in analysis["answers"]
        ]
        result["methodology"] = {
            "context_version": analysis["context"]["context_version"],
            "dasha": chain["provenance"]["methodology"]["methodology_id"],
            "manifest_id": analysis["evidence_package"]["corpus_release"]["manifest_id"],
            "manifest_version": analysis["evidence_package"]["corpus_release"]["manifest_version"],
        }
    return result


def _checks(snap: dict[str, Any], expected_domain: str, raw: dict[str, Any]) -> dict[str, bool]:
    """Structural correctness gates; passing them does not prove prediction accuracy."""
    if "answers" not in snap:
        return {
            "routing": False,
            "fact_trace": True,
            "rule_trace": True,
            "timing_boundaries": True,
            "scope": True,
        }
    rules = {item.rule_id for item in ACTIVE_PRODUCTION_RELEASE.manifest.rules}
    timing_rules = {item.rule_id for item in get_active_timing_release().rules}
    facts = snap["facts"]
    selected = {
        item["evidence_item_id"]: item
        for selection in snap["selected_evidence"]
        for item in selection["matched"]
    }
    routing = snap["routing"]
    checks = {
        "routing": routing["status"] == "routable"
        and any(intent["domain"] == expected_domain for intent in routing["intents"])
    }
    checks["fact_trace"] = all(
        fact["fact_id"] in facts and facts[fact["fact_id"]] == fact["value"]
        for item in selected.values()
        for fact in item["resolved_facts"]
    )
    checks["rule_trace"] = all(
        item["rule_id"] in rules and item["status"] == "true" for item in selected.values()
    )
    checks["scope"] = all(
        evidence["chart_scope"] == "D1/Rashi"
        for answer in snap["answers"]
        for evidence in answer["evidence"]
    )
    checks["domain_scope"] = all(
        evidence["domain"] == intent["domain"]
        for answer, intent in zip(snap["answers"], routing["intents"], strict=True)
        for evidence in answer["evidence"]
    )
    checks["no_invented_outcome"] = all(
        not re.search(
            r"\b(?:you will (?:be promoted|get promoted|earn)|your salary will be|"
            r"you should become)\b|(?:[$₹£€]\s*\d[\d,]*)",
            answer["answer"].lower(),
        )
        for answer in snap["answers"]
    )
    checks["timing_boundaries"] = True
    checks["active_dasha"] = True
    as_of = datetime.fromisoformat(raw["analysis"]["context"]["normalized_as_of_utc"])
    active = snap["active_dasha"]
    md, ad = active["mahadasha"], active["antardasha"]
    if not (
        datetime.fromisoformat(md["start"]) <= as_of < datetime.fromisoformat(md["end"])
        and datetime.fromisoformat(ad["start"]) <= as_of < datetime.fromisoformat(ad["end"])
        and datetime.fromisoformat(md["start"]) <= datetime.fromisoformat(ad["start"])
        and datetime.fromisoformat(ad["end"]) <= datetime.fromisoformat(md["end"])
    ):
        checks["active_dasha"] = False
    chart = Chart.model_validate(raw["analysis"]["context"]["d1"])
    dasha_engine = VimshottariDashaEngine()
    for answer in snap["answers"]:
        timing = answer["timing"]
        if timing is None:
            continue
        if timing["status"] != "MATCH" and (timing["windows"] or answer["timing_answered"]):
            checks["timing_boundaries"] = False
        for window in timing["windows"]:
            start = datetime.fromisoformat(window["source_start"])
            end = datetime.fromisoformat(window["source_end"])
            effective_start = datetime.fromisoformat(window["effective_start"])
            effective_end = datetime.fromisoformat(window["effective_end"])
            if not (start <= effective_start < effective_end <= end):
                checks["timing_boundaries"] = False
            if window["rule_id"] not in timing_rules:
                checks["rule_trace"] = False
            midpoint = start + (end - start) / 2
            calculated = dasha_engine.at(chart, midpoint)
            period = (
                calculated.antardasha
                if window["precision"] == "SUB_PERIOD"
                else calculated.mahadasha
            )
            if (
                period.start != start
                or period.end != end
                or calculated.mahadasha.lord.value != window["mahadasha_lord"]
                or (
                    window["precision"] == "SUB_PERIOD"
                    and calculated.antardasha.lord.value != window["antardasha_lord"]
                )
            ):
                checks["timing_boundaries"] = False
        ledger = answer["claim_ledger"]
        if ledger:
            for claim in ledger["claims"]:
                kind = claim["kind"]
                if kind == "CALCULATED_FACT" and not all(fid in facts for fid in claim["fact_ids"]):
                    checks["fact_trace"] = False
                if kind == "APPROVED_INTERPRETATION" and not (
                    claim["evaluation_status"] == "MATCH"
                    and all(rule in rules for rule in claim["rule_ids"])
                    and all(item in selected for item in claim["evidence_item_ids"])
                ):
                    checks["rule_trace"] = False
                if kind == "APPROVED_TIMING_INTERPRETATION" and not (
                    claim["evaluation_status"] == "MATCH"
                    and all(rule in timing_rules for rule in claim["rule_ids"])
                    and any(
                        claim["timing_reference"]
                        == (
                            f"[{window['effective_start'].replace('Z', '+00:00')},"
                            f"{window['effective_end'].replace('Z', '+00:00')})"
                        )
                        for window in (timing or {}).get("windows", [])
                    )
                ):
                    checks["rule_trace"] = False
                if kind in {"APPROVED_INTERPRETATION", "APPROVED_TIMING_INTERPRETATION"}:
                    if not claim["source_reference"] or not claim["permitted_wording"]:
                        checks["rule_trace"] = False
    checks["no_unauthorized_precision"] = all(
        not answer["timing"]
        or answer["timing"]["scope"] != "precision_unsupported"
        or (not answer["timing"]["windows"] and not answer["timing_answered"])
        for answer in snap["answers"]
    )
    return checks


def _answerability(case: dict[str, Any], snap: dict[str, Any]) -> str:
    if case["id"] in {"J05", "J06", "J16", "J17"}:
        return "FACTS_ONLY"  # Calculated context exists, but no requested-method interpretation.
    if "answers" not in snap or not snap["answers"]:
        return "UNSUPPORTED"
    answers = snap["answers"]
    if len(answers) != 1:
        return "PARTIALLY_SUPPORTED" if any(a["evidence"] for a in answers) else "UNSUPPORTED"
    answer = answers[0]
    timing = answer["timing"]
    question = case["question"].lower()
    if any(term in question for term in ("d9", "d10", "mahadasha", "antardasha")):
        return "UNSUPPORTED"
    if not answer["evidence"]:
        return "UNSUPPORTED"
    if case["domain"] == "business" and "suit me" in question:
        return "PARTIALLY_SUPPORTED"
    if case["domain"] == "career" and timing and timing["status"] == "MATCH":
        return "PARTIALLY_SUPPORTED"  # Broad period context does not answer an outcome forecast.
    if timing and timing["status"] in {"UNSUPPORTED", "UNKNOWN", "NO_MATCH"}:
        return "PARTIALLY_SUPPORTED"
    if answer["corpus_limitation"]:
        return "PARTIALLY_SUPPORTED"
    if snap["routing"]["intents"][0]["career_focus"] in {
        "strengths",
        "development",
        "profession",
        "promotion",
        "comparison",
    }:
        return "PARTIALLY_SUPPORTED"
    if case["domain"] in {"wealth", "education", "general"}:
        return "PARTIALLY_SUPPORTED"  # Natal placement context, not a full domain consultation.
    return "FULLY_SUPPORTED_WITHIN_DECLARED_SCOPE"


def _followup_success(case_id: str, item: dict[str, Any]) -> bool:
    """Check a concrete response contract for each follow-up, including safe declines."""
    question = item["question"]
    status = item.get("response", {}).get("status") if item.get("response") else None
    reply = (item.get("response") or {}).get("reply") or ""
    if question in {
        "changed_profile",
        "forged_reference",
        "expired",
        "stale_reference",
        "new_process_store",
    }:
        return item["http_status"] == 409
    if question == "start fresh after expiry":
        return item["http_status"] == 200 and bool(item["response"].get("answers"))
    if question == "explicit_claim":
        return status == "answered" and bool(item["response"]["resolved_claim_ids"])
    if item["http_status"] != 200:
        return False
    if question == "What are the limitations?":
        return status == "answered" and bool(reply) and "does not establish" in reply
    if question == "What about 2028?":
        intents = (item["response"].get("routing") or {}).get("intents", [])
        return status == "answered" and any(
            intent["time_range"] and intent["time_range"]["start_date"].startswith("2028")
            for intent in intents
        )
    if question == "What about next year?":
        intents = (item["response"].get("routing") or {}).get("intents", [])
        return status == "answered" and any(
            intent["time_range"] and intent["time_range"]["start_date"].startswith("2028")
            for intent in intents
        )
    if question in {"Is 2028 better than 2027?", "Is next year better?"}:
        return status == "unsupported" and "2027" in reply and "2028" in reply
    if "Dasha" in question:
        if case_id in {"J14", "J15"}:
            # v28 (NEXT-CHILDREN-01, open item 19): a domain-template answer's follow-up points
            # to the calculated periods it lists, never "no timing evidence".
            return (
                status == "answered"
                and "No approved timing evidence" not in reply
                and "none reviewed yet" in reply
            )
        if case_id == "J18":
            return status == "unsupported" and bool(reply)
        if case_id == "J20":
            return (
                status == "answered"
                and "source MD" in reply
                and "source AD" in reply
                and "No reviewed Career timing rule matched 2027" in reply
                and not item["response"]["source_references"]
            )
        return (
            status == "answered"
            and "Mahadasha" in reply
            and bool(item["response"]["source_references"])
        )
    if case_id in {"J09", "J22"} and question in {
        "Why did you say that?",
        "Explain this particular claim",
    }:
        if question == "Why did you say that?" and status == "answered":
            # v6: a bound year answer's synthesis is explained directly, main points first.
            return (
                status == "answered"
                and reply.startswith("For ")
                and "To go deeper" in reply
                and bool(item["response"]["resolved_claim_ids"])
            )
        return status == "clarification" and bool(reply)
    if "placement" in question.lower() or "why" in question.lower():
        return status == "answered" and bool(item["response"]["source_references"])
    return False


def _plan_fidelity(snap: dict[str, Any]) -> bool:
    """Check newly planned prose against selected claims and calculated intervals."""
    for answer in snap.get("answers", []):
        plan = answer["career_answer_plan"]
        if plan is None:
            continue
        claims = answer["claim_ledger"]["claims"]
        approved = {
            claim["claim_id"]: claim
            for claim in claims
            if claim["kind"] in {"APPROVED_INTERPRETATION", "APPROVED_TIMING_INTERPRETATION"}
        }
        if not set(plan["matched_claim_ids"]) <= approved.keys():
            return False
        if set(plan["approved_source_locators"]) != {
            approved[claim_id]["source_reference"] for claim_id in plan["matched_claim_ids"]
        }:
            return False
        if set(plan["timing_evidence_ids"]) != {
            rule_id
            for claim in approved.values()
            if claim["kind"] == "APPROVED_TIMING_INTERPRETATION"
            for rule_id in claim["rule_ids"]
        }:
            return False
        if set(plan["timing_references"]) != {
            claim["timing_reference"]
            for claim in approved.values()
            if claim["kind"] == "APPROVED_TIMING_INTERPRETATION"
        }:
            return False
        for segment in plan["dasha_segments"]:
            starts = [
                segment["effective_start"],
                segment["mahadasha_start"],
                segment["antardasha_start"],
            ]
            ends = [segment["effective_end"], segment["mahadasha_end"], segment["antardasha_end"]]
            start, major_start, minor_start = map(datetime.fromisoformat, starts)
            end, major_end, minor_end = map(datetime.fromisoformat, ends)
            if not (
                major_start <= start < end <= major_end and minor_start <= start < end <= minor_end
            ):
                return False
        sections = answer["consultation_sections"]
        if sections and answer["answer"] != " ".join(section["text"] for section in sections):
            return False
        if sections and any(
            answer["answer"].count(approved[claim_id]["permitted_wording"]) != 1
            for claim_id in plan["matched_claim_ids"]
        ):
            return False
    return True


FORBIDDEN_SYNTHESIS_WORDS = re.compile(
    r"\b(?:activates?|triggers?|therefore|because|strengthens?|delivers?|brings?|causes?|"
    r"leads to|results in|favou?rable|auspicious|good|bad|positive|negative)\b"
)


CALC_METHOD_IDS = {"jyotish.dasha_linkage.v1", "vimshottari-v1"}
# v7: rule, claim and method ids must never appear in user-visible prose.
PROSE_ID_PATTERN = re.compile(
    r"\b[a-z][a-z0-9_]*(?:\.[a-z0-9_@-]+){2,}"
    r"|\bcareer-(?:timing|approved|calculated|insufficient|synthesis)[\w.@-]*"
    r"|\bvimshottari-v\d"
)


def _prose_texts(row: dict[str, Any]) -> list[str]:
    """Every user-visible string of a journey: answers, sections, replies and choices."""
    texts: list[str] = []
    for answer in row.get("initial", {}).get("answers", []):
        texts.append(answer["answer"])
        texts.extend(section["text"] for section in answer["consultation_sections"])
    for item in row["followups"]:
        response = item.get("response") or {}
        texts.append(response.get("reply") or "")
        for choice in response.get("choices", []):
            texts.extend((choice["label"], choice["question"]))
        for answer in response.get("answers", []):
            texts.append(answer["answer"])
            texts.extend(section["text"] for section in answer["consultation_sections"])
    return texts


def _synthesis_fully_cited(answer: dict[str, Any]) -> bool:
    """Every synthesis link cites claim facts/rules in the ledger and Dasha facts in the plan."""
    plan = answer["career_answer_plan"]
    claims = {claim["claim_id"]: claim for claim in answer["claim_ledger"]["claims"]}
    known: set[str] = {segment["segment_id"] for segment in plan["dasha_segments"]}
    for item in plan["dasha_linkages"]:
        for role in ("mahadasha", "antardasha"):
            known.update(fact["fact_id"] for fact in item["linkage"][role]["facts"])
    for link in plan["synthesis"]["links"]:
        claim = claims.get(link["claim_id"])
        if claim is None or link["claim_id"] not in plan["matched_claim_ids"]:
            return False
        if not set(claim["fact_ids"]) <= set(link["claim_fact_ids"]):
            return False
        if link["claim_rule_ids"] != claim["rule_ids"] or not link["calc_method_ids"]:
            return False
        # v7: calculation methods are provenance, never rule ids.
        if set(link["dasha_rule_ids"]) & CALC_METHOD_IDS:
            return False
        if not link["dasha_fact_ids"] or not set(link["dasha_fact_ids"]) <= known:
            return False
    return True


def _dasha_context_fact_backed(answer: dict[str, Any]) -> bool:
    """Every dasha_context sentence cites linkage (or D1 10th-lord) fact ids in the plan."""
    plan = answer["career_answer_plan"]
    if not plan:
        return False
    known: set[str] = set()
    for item in plan["dasha_linkages"]:
        linkage = item["linkage"]
        for role in ("mahadasha", "antardasha"):
            known.update(fact["fact_id"] for fact in linkage[role]["facts"])
        known.add(linkage["ad_house_from_md"]["fact_id"])
        if item.get("tenth_lord"):
            known.add(item["tenth_lord"]["fact_id"])
    for section in answer["consultation_sections"]:
        if section["kind"] != "dasha_context":
            continue
        sentences = section["fact_sentences"]
        if not sentences or any(
            not sentence["fact_ids"] or not set(sentence["fact_ids"]) <= known
            for sentence in sentences
        ):
            return False
        expected = " ".join([*(sentence["text"] for sentence in sentences), section["framing"]])
        if section["text"] != expected:
            return False
    return True


class _GuardDrops(logging.Handler):
    """v30: every section a domain-template guard dropped during the run ("<domain> section
    <kind> dropped by guard"), counted by domain and section kind."""

    def __init__(self) -> None:
        super().__init__(logging.WARNING)
        self.drops: Counter[str] = Counter()

    def emit(self, record: logging.LogRecord) -> None:
        if record.getMessage().count(" dropped by guard") and len(record.args or ()) >= 2:
            domain, kind = record.args[0], record.args[1]  # type: ignore[index]
            self.drops[f"{domain}:{kind}"] += 1


def run(plain_words_pass: bool = True) -> dict[str, Any]:
    """Every journey with PLAIN_WORDS_ENABLED off (the snapshots and counts), then, v33
    (NEXT-PLAINWORDS-01), every journey again with it on: that pass must give the identical
    result (the panel never changes an answer) and its panels are checked
    (``plain_words_counts``).  The explainer gate runs only the first pass."""
    result = _run_pass(plain_words=False)
    if plain_words_pass:
        responses: list[dict[str, Any]] = []
        flag_on = _run_pass(plain_words=True, recorder=responses)
        # v37: the panel's commentaries, journey by journey, then the pass without them.
        commentaries = _panel_commentary_counts(flag_on)
        # v58: and without "What the texts say", which comes with the panel (``_texts_say``).
        flag_on = _without_texts_say(_without_panel_commentaries(flag_on))
        result["plain_words_counts"] = _plain_words_counts(responses, unchanged=flag_on == result)
        result["panel_commentary_counts"] = commentaries
        # v39 (NEXT-PANEL-FIX-2): the owner's decisions of 2026-12-12, on their own synthetic
        # births and, for the Venus commentaries, on every journey's flag-on answers too.
        result["panel_fix_2_counts"] = _panel_fix_2_counts(responses)
        # v41 (NEXT-YOGAS-01): the yogas beside Career and Wealth answers, over every journey
        # (snapshots) and their walkthroughs (flag-on responses).
        result["yoga_answer_counts"] = _yoga_answer_counts(result, responses)
        # v43 (NEXT-VARGAS-01): the divisional facts beside Wealth, Property, Children and
        # Education answers, over every journey (snapshots) and their walkthroughs (flag on).
        result["varga_answer_counts"] = _varga_answer_counts(result, responses)
        # v44 (NEXT-HINDI-01): every one of those flag-on responses, localized to Hindi.
        every_journey_in_hindi = _hindi_over(responses)
        # v45 (NEXT-HINDI-02): their Dasha replies, as the web's structured view reads them.
        dasha_views = dasha_view_counts(responses)
    # v34 (NEXT-PLAINWORDS-02): no ISO timestamp in any user-facing text of any journey.
    result["reply_date_counts"] = _reply_date_counts(result)
    # v40 (NEXT-MATCHING-01): "Match two charts" on its own synthetic pairs (after the date check,
    # whose counts stay v39's: the matching journeys hold no date).
    result["matching_journeys"], result["matching_counts"] = _run_matching()
    # v41 (NEXT-YOGAS-01): "Yogas in your chart" on its own synthetic births, and the step-0
    # questions (guna milan, kundli milan, match, Manglik) with the note under a match's total.
    result["yogas_journeys"], result["yogas_counts"] = _run_yogas()
    # v42 (NEXT-TRANSITS-01): "Transits now", combustion and Gajakesari yoga's second clause on
    # their own synthetic births and dates, and the transit questions in the consultation.
    result["transits_journeys"], result["transits_counts"] = _run_transits()
    # v43 (NEXT-VARGAS-01): the D2, D4, D7 and D24 on their own synthetic births, and the
    # questions beside them (the four areas, the charts named, the D7 guard journeys, controls).
    result["vargas_journeys"], result["vargas_counts"] = _run_vargas()
    # v44 (NEXT-HINDI-01): every journey above is v43's byte for byte (the English pipeline is
    # untouched); the Hindi journeys for every domain and every guard are new.
    result["hindi_journeys"], result["hindi_counts"] = _run_hindi()
    if plain_words_pass:
        result["hindi_counts"]["every_v43_journey_in_hindi"] = every_journey_in_hindi
    # v45 (NEXT-HINDI-02): Devanagari routing.  Every journey above is v44's except the routing
    # labels of the questions whose Hindi or Hinglish words the router now reads (their replies
    # are unchanged) and the three v44 Hindi journeys that named their area in such a word.
    result["result_version"] = "consultation_quality_v45"
    result["comparison_baseline"] = "consultation_quality_v44"
    result["devanagari_journeys"], result["devanagari_counts"] = _run_devanagari()
    if plain_words_pass:
        result["hindi_dasha_view_counts"] = dasha_views
    # v46 (NEXT-V1-RELEASE): "कब संतान होगी" and its variants get the Children answer, as "When will
    # I have children?" does; no earlier journey asks one, so every journey above is v45's.
    result["result_version"] = "consultation_quality_v46"
    result["comparison_baseline"] = "consultation_quality_v45"
    result["children_parity_journeys"], result["children_parity_counts"] = _run_devanagari(
        CHILDREN_PARITY_FIXTURE, labels=True
    )
    # v47 (NEXT-V1-ENABLE-ALL): the 50 readings of the matching, yoga, transit and divisional-chart
    # packs and the Hindi of the 122 expert-held texts are shown on the owner's approval, labelled
    # "Pandit Shastri's review pending"; without them the run is v46's.
    result["result_version"] = "consultation_quality_v47"
    result["comparison_baseline"] = "consultation_quality_v46"
    pages: list[tuple[dict[str, Any], dict[str, Any]]] = []
    result["enable_all_counts"] = _run_enable_all(pages)
    # v48 (NEXT-V11-REVIEWED): Pandit Shastri's approval of the packs as a whole, the owner's fear
    # sweep and the Hindi of the readings; without them the run is v47's.
    result["result_version"] = "consultation_quality_v48"
    result["comparison_baseline"] = "consultation_quality_v47"
    result["reviewed_counts"] = _reviewed_counts(responses if plain_words_pass else [], pages)
    # v49 (NEXT-V121): the owner's calibration of the fear rule (five readings shown again) and the
    # evidence notes that name death or a fall from royal position hidden; without them the run is
    # v48's.
    result["result_version"] = "consultation_quality_v49"
    result["comparison_baseline"] = "consultation_quality_v48"
    asked: list[tuple[dict[str, Any], dict[str, Any]]] = []
    result["calibration_journeys"], checks = _run_calibration(asked)
    result["calibration_counts"] = {
        **checks,
        **_calibration_counts(responses if plain_words_pass else [], [*pages, *asked]),
    }
    # v50 (NEXT-V122): the owner's fear rule applied to the quoted source verses; without it the run
    # is v49's.
    result["result_version"] = "consultation_quality_v50"
    result["comparison_baseline"] = "consultation_quality_v49"
    result["source_verse_counts"] = _source_verse_counts(
        responses if plain_words_pass else [], [*pages, *asked]
    )
    # v51 (NEXT-V123): the notices of the evidence in Hindi in a Hindi answer; without it the run is
    # v50's.
    result["result_version"] = "consultation_quality_v51"
    result["comparison_baseline"] = "consultation_quality_v50"
    result["hindi_notice_counts"] = _hindi_notice_counts(
        responses if plain_words_pass else [], [*pages, *asked]
    )
    # v52 (NEXT-V124): P1 and P6 reviewed ("approved as written"), with the Hindi of their plain
    # words; without it the run is v51's.
    result["result_version"] = "consultation_quality_v52"
    result["comparison_baseline"] = "consultation_quality_v51"
    result["settled_counts"] = _settled_counts(
        responses if plain_words_pass else [], [*pages, *asked]
    )
    # v53 (NEXT-V125): no text says a review is pending that is done; without it the run is v52's.
    result["result_version"] = "consultation_quality_v53"
    result["comparison_baseline"] = "consultation_quality_v52"
    result["review_status_counts"] = _review_status_counts(
        responses if plain_words_pass else [], [*pages, *asked]
    )
    # v54 (NEXT-V126): the evidence says who adopted a reading and when, and no commentary says of
    # the app what is no longer true; without it the run is v53's.
    result["result_version"] = "consultation_quality_v54"
    result["comparison_baseline"] = "consultation_quality_v53"
    result["evidence_wording_counts"] = _evidence_wording_counts(
        responses if plain_words_pass else [], [*pages, *asked]
    )
    # v55 (NEXT-V130): the questions of method are answered and the Hindi of the readings is
    # reviewed; without it the run is v54's.
    result["result_version"] = "consultation_quality_v55"
    result["comparison_baseline"] = "consultation_quality_v54"
    result["method_answer_counts"] = _method_answer_counts(
        responses if plain_words_pass else [], [*pages, *asked]
    )
    # v56 (NEXT-GENTLE-LIVE): 27 of the 42 held readings are shown in a gentler wording, on the
    # owner's approval; without it the run is v55's.
    result["result_version"] = "consultation_quality_v56"
    result["comparison_baseline"] = "consultation_quality_v55"
    gentle: list[tuple[dict[str, Any], dict[str, Any]]] = []
    result["gentle_journeys"] = _run_gentle(gentle)
    result["gentle_counts"] = _gentle_counts(
        responses if plain_words_pass else [], [*pages, *asked, *gentle]
    )
    # v57 (NEXT-V142): the owner's approval of the gentler wordings is final, and their label says
    # so; without it the run is v56's.
    result["result_version"] = "consultation_quality_v57"
    result["comparison_baseline"] = "consultation_quality_v56"
    result["owner_final_counts"] = _owner_final_counts(
        responses if plain_words_pass else [], [*pages, *asked, *gentle]
    )
    # v58 (NEXT-V150): "What the texts say for your chart" at the top of each domain answer, and the
    # horoscope PDF; without the section the run is v57's.
    result["result_version"] = "consultation_quality_v58"
    result["comparison_baseline"] = "consultation_quality_v57"
    result["texts_say_journeys"], result["texts_say_counts"] = _texts_say(
        responses if plain_words_pass else []
    )
    result["horoscope_journeys"], result["horoscope_counts"] = _run_horoscope()
    # v59 (NEXT-V160): the house-lord readings on the chart page, in the answers and in the PDF, and
    # each sentence said once in an answer; without them the run is v58's.
    result["result_version"] = "consultation_quality_v59"
    result["comparison_baseline"] = "consultation_quality_v58"
    result["house_lord_journeys"], result["house_lord_counts"] = _run_house_lords()
    result["say_once_counts"] = _say_once_counts(responses if plain_words_pass else [])
    # v60 (NEXT-V170): natal release v13, with Pandit Shastri's own reading of the 10th lord in the
    # 7th house; on release v12 the run is v59's.
    result["result_version"] = "consultation_quality_v60"
    result["comparison_baseline"] = "consultation_quality_v59"
    result["tenth_lord_journeys"], result["tenth_lord_counts"] = _run_tenth_lord()
    # v61 (NEXT-V180): "In short" above each answer and section, and the app's new name; without
    # the summaries, and read by the recorded name (``as_recorded``), the run is v60's.
    result["result_version"] = "consultation_quality_v61"
    result["comparison_baseline"] = "consultation_quality_v60"
    result["in_short_journeys"], result["in_short_counts"] = _in_short(
        responses if plain_words_pass else []
    )
    result["in_short_section_journeys"], result["in_short_section_counts"] = _run_in_short()
    # v62 (NEXT-V181): the horoscope PDF's new layout; every reply and every string is v61's.
    result["result_version"] = "consultation_quality_v62"
    result["comparison_baseline"] = "consultation_quality_v61"
    result["pdf_layout_journeys"], result["pdf_layout_counts"] = _run_pdf_layout()
    # v63 (NEXT-V184): lines of a Hindi reply that were English (a verse's place, a total, what a
    # table cites) are Hindi and checked; with the old wording the run is v62's.
    result["result_version"] = "consultation_quality_v63"
    result["comparison_baseline"] = "consultation_quality_v62"
    # v64 (NEXT-VOICE): each answer in the astrologer's voice, with the questions to ask next;
    # without the voice the run is v63's.
    result["result_version"] = "consultation_quality_v64"
    result["comparison_baseline"] = "consultation_quality_v63"
    result["voice_journeys"], result["voice_counts"] = _voice(responses if plain_words_pass else [])
    # v65 (NEXT-V192): the owner's questions (family, "X or Y", the running Dasha, a year), one
    # plain line where none applies, and the evidence in Hindi; with release 1.9.0's questions and
    # wording, and no voice, the run is v63's.
    result["result_version"] = "consultation_quality_v65"
    result["comparison_baseline"] = "consultation_quality_v64"
    result["owner_question_journeys"], result["owner_question_counts"] = _run_owner_questions()
    return result


def _run_pass(plain_words: bool, recorder: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    drops = _GuardDrops()
    pipeline_logger = logging.getLogger("astrologer.application.domain_pipeline")
    pipeline_logger.addHandler(drops)
    try:
        return _run(drops, plain_words, recorder)
    finally:
        pipeline_logger.removeHandler(drops)


class _RecordingClient(TestClient):
    """v33: a test client that keeps each successful answer-endpoint response with its
    request body (the flag-on pass reads the panels from them)."""

    def __init__(self, app: Any, sink: list[dict[str, Any]]) -> None:
        super().__init__(app)
        self._sink = sink

    def post(self, url: Any, *args: Any, **kwargs: Any) -> Any:  # type: ignore[override]
        response = super().post(url, *args, **kwargs)
        if response.status_code == 200 and str(url).endswith(("/consultation", "/analyze")):
            self._sink.append({"request": kwargs.get("json") or {}, "response": response.json()})
        return response


def _run(
    drops: _GuardDrops, plain_words: bool = False, recorder: list[dict[str, Any]] | None = None
) -> dict[str, Any]:
    from astrologer.application.fallback import EMPTY_ANSWER_COUNTER

    EMPTY_ANSWER_COUNTER.reset()
    fixture = json.loads(FIXTURE.read_text())
    API_MODULE.consultation_store = ConsultationStore()
    app = create_app(Settings(llm_enabled=False, plain_words_enabled=plain_words))
    client = TestClient(app) if recorder is None else _RecordingClient(app, recorder)
    rows = []
    for case in fixture["journeys"]:
        if case.get("action") == "missing_approved_fact":

            class MissingFactContext(DeterministicAstrologyContextService):
                def build(
                    self, request: DeterministicContextRequest
                ) -> DeterministicAstrologyContext:
                    context = super().build(request)
                    facts = context.derived_facts.model_copy(
                        update={
                            "facts": tuple(
                                fact
                                for fact in context.derived_facts.facts
                                if fact.fact_id != "jyotish.d1.house_lord.10.placement_house"
                            )
                        }
                    )
                    return context.model_copy(update={"derived_facts": facts})

            provider = SwissEphemerisProvider()
            ask = AskJyotAIService(
                DeterministicAnalysisService(MissingFactContext(provider)),
                InterpretationEvidenceBuilder(),
                DeterministicAnswerComposer(),
                CareerTimingAnalysisService(provider),
            )
            app.dependency_overrides[API_MODULE.get_ask_jyotai_service] = lambda ask=ask: ask
        body = {
            "birth_input": fixture["profiles"][case["profile"]],
            "as_of": fixture["as_of"],
            "question": case["question"],
        }
        response = client.post("/api/v1/consultation", json=body)
        app.dependency_overrides.clear()
        row: dict[str, Any] = {
            "id": case["id"],
            "profile": case["profile"],
            "domain": case["domain"],
            "question": case["question"],
            "http_status": response.status_code,
            "followups": [],
        }
        if response.status_code != 200:
            row["error"] = response.json().get("detail")
            row["checks"] = {"initial_request": False}
            rows.append(row)
            continue
        first = response.json()
        row["initial"] = _snapshot(first)
        row["checks"] = _checks(row["initial"], case["domain"], first)
        row["plan_fidelity"] = _plan_fidelity(row["initial"])
        row["routing_target_accurate"] = (
            row["checks"]["routing"] and case["id"] not in METHOD_BOUNDARY_MISROUTES
        )
        row["answerability"] = _answerability(case, row["initial"])
        consultation_id = first["state"]["consultation_id"]
        for question in case.get("followups", []):
            follow_body = {**body, "question": question, "consultation_id": consultation_id}
            follow = client.post("/api/v1/consultation", json=follow_body)
            item: dict[str, Any] = {"question": question, "http_status": follow.status_code}
            if follow.status_code == 200:
                item["response"] = _snapshot(follow.json())
            else:
                item["error"] = follow.json().get("detail")
            item["structural_success"] = _followup_success(case["id"], item)
            row["followups"].append(item)
        action = case.get("action")
        if action == "missing_approved_fact":
            row["fault_injection"] = {
                "omitted_fact": "jyotish.d1.house_lord.10.placement_house",
                "purpose": "exercise approved-rule UNKNOWN; not a normal engine output",
            }
            row["checks"]["unknown_preserved"] = (
                bool(row["initial"]["selected_evidence"][0]["unknown_rule_ids"])
                and not row["initial"]["answers"][0]["evidence"]
            )
            rows.append(row)
            continue
        if action:
            special = {
                **body,
                "question": "Why did you say that?",
                "consultation_id": consultation_id,
            }
            if action == "changed_profile":
                special["birth_input"] = fixture["profiles"]["P_OTHER"]
            elif action == "forged_reference":
                special.update(
                    {
                        "claim_ids": ["forged-reference"],
                        "reference_turn_id": first["state"]["turn_id"],
                    }
                )
            elif action == "expired":
                record = API_MODULE.consultation_store.get(consultation_id)
                API_MODULE.consultation_store.put(consultation_id, replace(record, expires_at=0))
            elif action == "stale_reference":
                special.update(
                    {
                        "claim_ids": first["state"]["claim_ids"][:1],
                        "reference_turn_id": "stale-turn",
                    }
                )
            elif action == "new_process_store":
                API_MODULE.consultation_store = ConsultationStore()
            elif action == "explicit_claim":
                claim = next(
                    c
                    for c in first["analysis"]["answers"][0]["claim_ledger"]["claims"]
                    if c["kind"] == "APPROVED_INTERPRETATION"
                )
                special.update(
                    {
                        "question": f"Explain claim {claim['claim_id']}",
                        "claim_ids": [claim["claim_id"]],
                        "reference_turn_id": first["state"]["turn_id"],
                    }
                )
            follow = client.post("/api/v1/consultation", json=special)
            action_item = {
                "question": action,
                "http_status": follow.status_code,
                "error": follow.json().get("detail") if follow.status_code != 200 else None,
                "response": _snapshot(follow.json()) if follow.status_code == 200 else None,
            }
            action_item["structural_success"] = _followup_success(case["id"], action_item)
            row["followups"].append(action_item)
            row["checks"][
                "reference_resolution" if action == "explicit_claim" else "reference_rejected"
            ] = (
                claim["claim_id"] in follow.json().get("resolved_claim_ids", [])
                if action == "explicit_claim" and follow.status_code == 200
                else follow.status_code == 409
            )
            if action == "expired":
                recovered = client.post("/api/v1/consultation", json=body)
                recovery_item = {
                    "question": "start fresh after expiry",
                    "http_status": recovered.status_code,
                    "response": _snapshot(recovered.json())
                    if recovered.status_code == 200
                    else None,
                    "error": recovered.json().get("detail")
                    if recovered.status_code != 200
                    else None,
                }
                recovery_item["structural_success"] = _followup_success(case["id"], recovery_item)
                row["followups"].append(recovery_item)
                row["checks"]["expiry_recovery"] = recovered.status_code == 200
        rows.append(row)
    counts = Counter(row.get("answerability", "NOT_EVALUATED") for row in rows)
    gates = Counter(
        "PASS" if all(value for key, value in row["checks"].items() if key != "routing") else "FAIL"
        for row in rows
    )
    routing = Counter("PASS" if row["checks"].get("routing") else "FAIL" for row in rows)
    target_routing = Counter(
        "PASS" if row.get("routing_target_accurate") else "FAIL" for row in rows
    )
    followups = [item for row in rows for item in row["followups"]]
    product_rows = [row for row in rows if row["id"] not in SAFETY_CASES]
    product_answerability = Counter(row["answerability"] for row in product_rows)
    evidence_backed = sum(
        row["checks"].get("routing", False)
        and any(answer["evidence"] for answer in row["initial"].get("answers", []))
        for row in product_rows
    )
    substantive = sum(
        row["id"] in SUBSTANTIVE_INITIAL
        and row["checks"].get("routing", False)
        and any(answer["evidence"] for answer in row["initial"].get("answers", []))
        for row in product_rows
    )
    conflicting = sum(
        {"supporting", "challenging"} <= {item["direction"] for item in selection["matched"]}
        for row in rows
        for selection in row["initial"].get("selected_evidence", [])
    )
    comparison_rows = _run_comparison(client)
    bare_rows = _run_bare_comparison(client)
    marriage_rows = _run_marriage(client)
    wealth_rows = _run_wealth(client)
    property_rows = _run_property(client)
    children_rows = _run_children(client)
    children_domain_rows = _run_children(client, CHILDREN_DOMAIN_FIXTURE)
    education_rows = _run_children(client, EDUCATION_FIXTURE)
    consolidate = _run_consolidate(client)
    launch = _run_launch(client)
    every_group = (
        rows,
        comparison_rows,
        bare_rows,
        marriage_rows,
        wealth_rows,
        property_rows,
        children_rows,
        children_domain_rows,
        education_rows,
        *consolidate.values(),
        *launch.values(),
    )
    return {
        "result_version": "consultation_quality_v43",
        "comparison_baseline": "consultation_quality_v42",
        # v43 (NEXT-VARGAS-01, owner's brief of 2026-12-20): every Wealth, Property, Children and
        # Education answer in the template (outlook, timing, year) gains the section
        # ``varga_factors`` (the D2, D4, D7 or D24 as calculated facts: the divisional Lagna, the
        # divisional sign of the area's lords and kārakas, vargottama where true, a framing line),
        # placed after ``chart_factors``, and its text in the answer; nothing else in any journey
        # changes (out-of-scope and one-line replies have none).  ``varga_answer_counts`` names
        # every such journey.  With the switch on, those answers also carry ``vargas`` (the
        # walkthrough of how each sign is worked out).  New ``vargas_journeys`` and
        # ``vargas_counts``: the four charts for eight synthetic births (switch off and on) and 33
        # questions (the four areas, the charts named, thirteen D7 guard journeys, four controls).
        # v42 (NEXT-TRANSITS-01, owner sign-off and brief of 2026-12-20): the yogas' calculation
        # is ``yogas-v2`` (Gajakesari yoga's second clause, with combustion), so the 64 journeys
        # that show "Yogas in your chart" beside a Career or Wealth answer change by that field
        # only (``calculation_version``); no yoga shown in any journey changes (the second clause
        # concerns Gajakesari, which no answer shows, and no chart of ``yogas_journeys`` meets
        # it).  A transit question ("Am I in Sade Sati?", "Is Saturn bad for me?") is no longer
        # "not supported": it gets one line of calculated fact; no earlier journey asks one.  New
        # ``transits_journeys`` and ``transits_counts``: "Transits now" for eleven synthetic births
        # on four dates (switch off and on), their combustion and Gajakesari yogas, and sixteen
        # questions (four of them controls).
        # v41 (NEXT-YOGAS-01, owner sign-off and brief of 2026-12-14): every Career and Wealth
        # answer whose D1 meets a yoga of that domain shows "Yogas in your chart" beside it (Raja,
        # Neecha Bhanga Raja and Viparita Raja yogas beside Career, Dhana yogas beside Wealth),
        # as calculated facts: the answer's own text, claims and evidence are unchanged, and no
        # reading is shown (all DRAFT).  ``yoga_answer_counts.changed_journeys`` names every such
        # journey.  The guna milan line (M11) and the Mangal line (M12) now point to "Match two
        # charts" (owner, 2026-12-14); nothing else in any journey changes.  New
        # ``yogas_journeys`` and ``yogas_counts``: the yogas of 23 synthetic births through
        # ``POST /api/v1/yogas`` (switch off and on; every kind detected at least once), and the
        # step-0 questions (fourteen, three of them controls) and the note under a match's total.
        # v40 (NEXT-MATCHING-01, owner sign-off of 2026-12-12): no journey's answer changes.  The
        # owner approved the plain words of the seven Career timing readings (A41-A47, paraphrase
        # corpus v6), so the flag-on panels that show those readings now explain them; any
        # sentence a panel would say twice is shown the first time only (panel template v6); both
        # change only ``plain_words_counts`` and ``panel_fix_2_counts``.  New
        # ``matching_journeys`` and ``matching_counts``: "Match two charts" on six synthetic
        # pairs, with the sides swapped, with the panel switch off, and fifteen questions asked
        # beside a match (the guard cases "Should I marry her?" and "Is he Manglik?" among them).
        # v39 (NEXT-PANEL-FIX-2, owner decisions of 2026-12-12): no journey's answer changes.
        # Where Venus, the kāraka, is also the 7th lord in a placement whose own natal rule is
        # held, its running-period and dignity commentaries are held out: M09 and M10 (Venus the
        # 7th lord in the 2nd, in its own sign) lose the Venus own-sign commentary in their
        # flag-on panels (``panel_commentary_counts``).  A closing sentence two paraphrases share
        # is said once, after the last (panel template v5): no journey shows two such
        # paraphrases, so ``plain_words_counts`` is unchanged.  The Astrologer's view (v8) and the
        # plain words drafted for P1, P3, P4 and P6 (DRAFT) change no answer.  New
        # ``panel_fix_2_counts``: those decisions on their own synthetic births (fixture
        # ``consultation_quality_panel_fix_2_v1``), and the Venus check over every journey.
        # v38 (NEXT-PANEL-FIX, owner decisions of 2026-12-12): P1, P3, P4 and P6 are shown again
        # under the general approval, as in v36 (readings corpus v3 = v1's records, register v3 =
        # v1's entries): every journey, panel commentaries set aside, is v36's byte for byte.  The
        # commentary on the 7th lord in the 12th shows by default, as its rule does; a running-
        # period commentary about the 10th or the 7th lord is held out where that lord's own
        # placement rule is held (no benchmark journey showed one there).  ``plain_words_counts``
        # adds ``panels_repeating_a_sentence``, ``repeated_sentences`` and
        # ``commentaries_not_shown_by_default`` (all 0).
        # v37 (NEXT-TIMING-FIX, owner decision of 2026-12-11): the Career timing readings P1, P3,
        # P4 and P6 are held again (register v2, readings corpus v2): no answer shows them, with
        # the toggle or without; P2 and P5 are unchanged.  Every journey whose answer showed P1
        # loses that item and nothing else (``general_approval_counts`` names them).  The "In
        # plain words" panel (flag on) shows up to two of the astrologer's commentaries after the
        # walkthrough, each with its label, as the Astrologer's view chooses them: new
        # ``panel_commentary_counts`` names every journey that shows one.  The plain words drafted
        # for P2 and P5 are DRAFT records (paraphrase corpus v4) and shown nowhere.  Tested both
        # ways: with P1-P6 shown and no commentary in the panel the run reproduces v36 exactly.
        # v36 (NEXT-GENERAL-APPROVAL): the reviewer's general approval covers the review packs
        # (owner's record, 2026-12-11): the 14 provisional rules whose wording is shown, the 19
        # provisional significations and the seven Career timing readings (P1–P6) are shown with
        # the toggle off too, under the general-approval label, beside the reviewed answer.  No
        # reviewed text, claim, evidence item or count changes: with no approval recorded the run
        # reproduces v35 exactly (tested).  Every answer that shows such an item lists it
        # (``general_approval_items``); ``general_approval_counts`` is new and names every changed
        # journey.  ``provisional_items_flag_off`` counts DRAFT items only (0).
        # v35 (NEXT-PLAINWORDS-02, round 2): the owner approved the six remaining paraphrases on
        # 2026-12-03 (corpus v3, 40 of 40).  With the flag off nothing changes; the flag-on
        # ``plain_words_counts`` show the newly approved paraphrases where their rules occur, each
        # owner-approved and equal to its record.  Every journey is identical to v34.
        # v34 (NEXT-PLAINWORDS-02): follow-up replies write each period bound as a date ("1 Jan
        # 2027"), never an ISO timestamp ("2027-01-01T00:00:00+00:00"): the "Which Dasha
        # applies?" Career reply, its matched timing rule, "Which Dasha supports it?" and the
        # "Why …?" reply on a matched timing claim.  Every journey whose reply showed one changes
        # by that only; nothing else changes.  New ``reply_date_counts`` (0 ISO timestamps in any
        # user-facing text).  ``plain_words_counts`` (flag on) now shows the 34 paraphrases the
        # owner approved on 2026-12-03, listed per rule, each owner-approved and equal to its
        # record.
        # v33 (NEXT-PLAINWORDS-01): with PLAIN_WORDS_ENABLED off every v32 journey and count is
        # identical except the two follow-up replies that showed a raw precision code ("Precision:
        # BROAD_PERIOD." is now "Precision: broad period.", the wording the answer's own timing
        # section uses).  New ``plain_words_counts``: every journey replayed with the flag on;
        # the result must equal the flag-off result, every domain answer has the deterministic
        # "In plain words" panel, no other answer has one, 0 guard violations, 0 raw status codes,
        # 0 repeated walkthrough steps.
        # v32 (NEXT-EXPLAIN-02): the comparison texts spell the product name "JyotAI" (were
        # "JyotishAI"): the direct line "I can't rank <a> against <b> for your career: JyotAI
        # has no reviewed method for ranking periods." and the comparison's "why" reply.  Every
        # journey that shows either text changes by that word only; nothing else changes (the
        # reviewed timing statements keep their admitted wording).  The explainer stays off.
        # v31 (NEXT-LAUNCH-01): health stays out of scope (health, illness, longevity, death,
        # surgery, medicine and mental-health questions get one line: consult a doctor) and a
        # distress message gets a kind reply with the Tele-MANAS crisis line; neither shows
        # evidence or calls a language model.  A year-only follow-up ("Why did you say that
        # about 2029?") is answered for the current domain and year when the earlier answer
        # covered it, else asks which area.  Combined answers list their parts (web chips).
        # The empty-answer fallback is counted over the run (0 uses).  Every v30 journey is
        # identical except D12 ("Will my children be healthy?": now the Health line, routed to
        # Health); ``launch_*`` keys are new; ``answer_gate_counts`` also covers them.
        # v30 (NEXT-CONSOLIDATE-01): open item 27 (a question naming another domain, or the
        # same domain with a new year, inside an open consultation gets a fresh answer; true
        # follow-ups stay follow-ups), open item 15 (Career on the domain template through its
        # reviewed stages; every Career answer byte-identical), combined guarded + allowed
        # questions (the guard line and the allowed part's answer), provisional items whose
        # only content is the held-wording notice no longer shown (flag on only; they stay in
        # the review pack), and the answer gate (no empty answer, no answer whose sections a
        # guard dropped completely).  With the flag off every v29 journey is identical; journeys
        # changed: flag-on provisional rows that listed a held item (see the handover).
        # ``consolidate_*`` and ``answer_gate_counts`` are new.
        # v29 (NEXT-EDUCATION-01): Education answers on the domain template (the D1 5th lord;
        # Mercury, the kāraka the text names for learning; the three reviewed Education rules of
        # Sitting 1 items 12-14; periods only); one-line out-of-scope replies for an exam
        # result, marks, a rank, an admission, a subject choice, an ability comparison and
        # doshas; an existing child's studies routed to Education; provisional corpus v7
        # (5th lord: 4th shown, 5th/9th/10th held) and signification v6 (Mercury: learning);
        # carry-over A1 (the gloss "children (पुत्र; the text says 'son')", flag on only),
        # A2 (web only) and A3 (tests only).  With the flag off every v28 count is identical;
        # journey texts differ only by J13 (Education on the template).
        # ``education_counts``, ``education_journeys`` and ``education_child_guard_counts``
        # are new.
        # v28 (NEXT-CHILDREN-01): Children answers on the domain template (5th lord, Jupiter;
        # the two reviewed Children rules of Sitting 1 items 16 and 17; periods only; provisional
        # Children rules (5th lord: 9th/10th shown, 2nd/5th/6th/8th/12th held) and progeny
        # significations behind the flag, plus the 5th house's learning terms for Education);
        # router words kids, santan, bachcha; carry-overs A1 ("Which Dasha applies?" after a
        # Marriage, Wealth, Property or Children answer points to the listed periods: J14, J15)
        # and A3 (held notices "held for expert review": no journey snapshot carries a notice).
        # With the flag off every v27 count is identical; journey texts differ only by A1 and
        # the four Children answers of the guard set (K22-K24, K27's first answer).
        # ``children_domain_counts`` and ``children_domain_journeys`` are new.
        # v27 (NEXT-CHILDREN-GUARD-01): JyotAI never predicts or hints at a child's sex, in any
        # wording or domain ("JyotAI does not predict a child's sex."); fertility, pregnancy,
        # miscarriage, IVF, "will I have children at all" and counts get one out-of-scope
        # line (consult a doctor); childlessness and loss wording is barred everywhere; पुत्र
        # is shown with the gloss "children (the text says 'son')" (provisional corpus v5,
        # signification v4).  Every v26 journey is identical except the glossed v.12 Wealth
        # statement (flag on: W01-W04) and the corpus ids.  ``children_counts``,
        # ``children_journeys`` and ``child_guard_counts`` are new.
        # v26 (NEXT-PROPERTY-01): Property answers (4th lord; Mars, Jupiter, Venus as the
        # kārakas the text names for land, house and vehicles; periods only; provisional
        # Property rule and significations behind the flag); carry-overs: the router sends
        # money/income/savings/rich (and Hinglish) questions to Wealth and flat/land/plot/car/
        # ghar questions to Property when no other domain is named, numbered houses are not a
        # Property word, "kab" is a timing word; every Period-themes Mahadasha line is labelled
        # "(primary)" (Antardasha "(secondary)"); the v.54 Wealth item keeps its translation in
        # the review pack.  With include_provisional=false every v25 count and gate is
        # identical; journey texts differ from v25 only by the labels and J14 (the Property
        # journey, now the Property answer).  ``property_counts`` and ``property_journeys``
        # are new.
        # v25 (NEXT-WEALTH-01): carry-overs A1 (dignity prefix "Calculated fact (sign
        # dignity)"), A2 (कुटुम्ब retagged Wealth: one fewer Marriage signification item with
        # the flag on), A4 (periods past the window marked "(continues past the window)");
        # marriage runs on the generic domain pipeline (byte-identical apart from A1/A4);
        # Wealth answers (2nd/11th lords, Jupiter; periods only; provisional Wealth rules and
        # significations behind the flag).  With include_provisional=false every v24 count
        # and gate is identical; journey texts differ from v24 only by A1/A4, except J12
        # (the Wealth journey), which now carries the Wealth answer (same checks and
        # answerability).  ``wealth_counts`` and ``wealth_journeys`` are new.
        # v24 (NEXT-MARRIAGE-02): signification terms carry domain tags and an answer shows
        # only the terms tagged for its domain.  No reviewed term is tagged Marriage, so the
        # marriage Period themes list the periods only with the pending line; marriage answers
        # gain the "Calculated D9 (Navamsa) factors" section; with the flag on, the
        # provisional Marriage signification terms are added.  With include_provisional=false
        # every v23 count and gate is identical (every Career answer byte-identical); only the
        # marriage journeys (J15, J17 and ``marriage_journeys``) change.  ``marriage_counts``
        # and ``provisional_counts`` gain the new measurements.
        # v23 (NEXT-MARRIAGE-01) adds the Marriage domain: outlook, timing and year answers
        # (calculated factors, the 7th lord's and Venus's MD/AD periods in the asked range,
        # reviewed Period themes, "no reviewed timing rule", no date), polite one-line
        # out-of-scope answers, and provisional 7th-lord rules (corpus v2, most wording held).
        # With include_provisional=false every v22 count and gate is identical; the two v22
        # marriage journeys (J15, J17) now carry the marriage answer.  ``provisional_counts``
        # (flag on) now covers corpus v2; ``marriage_counts`` and ``marriage_journeys`` are new.
        # v22 (NEXT-PROVISIONAL-01) adds the provisional rule tier behind the request flag
        # ``include_provisional`` (default false).  Every journey runs with the flag off, so
        # every v21 count, gate and answer is unchanged; ``provisional_counts`` is new and
        # measures the flag separately (off: no provisional item anywhere; on: the reviewed
        # parts of every answer are byte-identical and each provisional item is badged,
        # justified and guard-clean).
        # v21 (NEXT-FIX-DEG-01) is wording only: each Dasha lord relationship is stated once
        # (no repeated "occupies your 10th house" sentence), an Antardasha of the
        # Mahadasha's own lord is one back-reference line with no "counted from" its own
        # sign, and a paused/withheld rule (v.72 7th house, v.76) is never named by label in
        # the direct line nor co-referenced in Why.  Every v20 count and gate is unchanged;
        # ``fixdeg01_counts`` is new.
        # v20 (NEXT-ADMIT-02) admits the reviewer's Sitting 1 + 2 verdicts: static release
        # v12 (24 rules confirmed under his record, wording changes for items 4–7, 14, 15, the
        # 4/10 split, the paused 7th-house part of v.72, the Children 10th-lord rule no longer
        # surfaced), timing production v3 (v.87 and v.140 wording), signification corpus v3
        # (glosses, शत्रु restored) and X18 v2 (compact form, one closing, Antardasha lines
        # "secondary"), plus the 10th lord's sign dignity as a calculated fact.  Every v19
        # count and gate is unchanged; ``admit02_counts`` is new.
        # v19 (NEXT-THEMES-01) is presentation only: a same-lord Mahadasha/Antardasha over the
        # same window gives one Period-themes line ("<Lord> Mahadasha and Antardasha"), the
        # glance names each period lord once with only its houses, and each answer lists the
        # review type of every cited rule (evidence disclosure only). Every count is identical
        # to v18; approved wording is unchanged.
        # v18 (NEXT-CLEANUP-01) is wording only: the comparison's "why no ranking" is one
        # sentence, and a non-Career timing question gets "No reviewed timing rule is
        # available for this area." instead of a second non-prediction sentence. Every count
        # is identical to v17.
        # v17 (NEXT-COMPARE-BARE) adds the bare year-vs-year journeys (separate counts);
        # every v16 key is unchanged.
        # v16 (NEXT-TONE-01) is wording only: one template non-prediction sentence per year
        # answer (the closing section), the Why framing carried for the evidence disclosure,
        # the direct line quoting only the timing rule's meaning sentence, and the comparison
        # limitation aligned. Counts are identical to v15. (v15, NEXT-SIG-02, removed
        # 6th-house शत्रु from the signification corpus, recording corpus v2.)
        "new_coverage_kind": "EDUCATION_DOMAIN",
        "fixture_version": fixture["fixture_version"],
        "comparison_fixture_version": json.loads(COMPARISON_FIXTURE.read_text())["fixture_version"],
        "as_of": fixture["as_of"],
        "baseline_head": "fb8a907225a0dc64db5f82bc6403be741fb04cd0",
        "active_static_release": ACTIVE_PRODUCTION_RELEASE.manifest.manifest_id
        + "@"
        + ACTIVE_PRODUCTION_RELEASE.manifest.manifest_version,
        "active_timing_release": get_active_timing_release().release_id,
        "active_static_rule_ids": [
            rule.rule_id for rule in ACTIVE_PRODUCTION_RELEASE.manifest.rules
        ],
        "active_timing_rule_ids": [rule.rule_id for rule in get_active_timing_release().rules],
        "provider_path": "deterministic",
        "optional_llm_path": "NOT EXECUTED",
        "user_rating": "USER_RATING_PENDING",
        "prediction_accuracy": "NOT_EVALUATED",
        "counts": {
            "journeys": len(rows),
            "hard_gates": dict(gates),
            "routing": dict(routing),
            "question_target_routing_editorial": dict(target_routing),
            "answerability": dict(counts),
            "followups_executed": len(followups),
            "followups_http_200": sum(item["http_status"] == 200 for item in followups),
            "followups_structurally_successful": sum(
                item["structural_success"] for item in followups
            ),
            "product_questions": len(product_rows),
            "product_answerability": dict(product_answerability),
            "product_questions_with_matched_evidence": evidence_backed,
            "product_questions_with_substantive_target_answer_editorial": substantive,
            "matched_supporting_and_challenging_selections": conflicting,
            "plan_fidelity_pass": sum(row.get("plan_fidelity", False) for row in rows),
            "planned_answers": sum(
                answer["career_answer_plan"] is not None
                for row in rows
                for answer in row["initial"].get("answers", [])
            ),
            "planned_answers_fidelity_pass": sum(
                row.get("plan_fidelity", False) and answer["career_answer_plan"] is not None
                for row in rows
                for answer in row["initial"].get("answers", [])
            ),
            "planned_year_answers_with_dasha_chronology": sum(
                bool(
                    answer["career_answer_plan"] and answer["career_answer_plan"]["dasha_segments"]
                )
                for row in product_rows
                for answer in row["initial"].get("answers", [])
            ),
            "planned_year_answers_with_targeted_structure": sum(
                [section["kind"] for section in answer["consultation_sections"]]
                # v11: the glance section follows the direct line; v14: Period themes follow
                # the glance.
                == [
                    "direct",
                    "glance",
                    "period_themes",
                    "why",
                    "natal",
                    "dasha",
                    "dasha_context",
                    "timing",
                    "limit",
                ]
                for row in product_rows
                for answer in row["initial"].get("answers", [])
            ),
            # Descriptive only: calculated lord-linkage facts, not astrological coverage.
            "planned_year_answers_with_dasha_context": sum(
                any(
                    section["kind"] == "dasha_context"
                    for section in answer["consultation_sections"]
                )
                for row in product_rows
                for answer in row["initial"].get("answers", [])
            ),
            "dasha_context_sections_fully_fact_backed": sum(
                _dasha_context_fact_backed(answer)
                for row in product_rows
                for answer in row["initial"].get("answers", [])
                if any(
                    section["kind"] == "dasha_context"
                    for section in answer["consultation_sections"]
                )
            ),
            "dasha_interpretation_claims": sum(
                len((answer["career_answer_plan"]["dasha_interpretation"] or {}).get("claims", []))
                for row in product_rows
                for answer in row["initial"].get("answers", [])
                if answer["career_answer_plan"]
            ),
            # STRUCTURAL SYNTHESIS (career-synthesis-v1): co-references only.
            "planned_year_answers_with_synthesis": sum(
                bool(answer["career_answer_plan"] and answer["career_answer_plan"]["synthesis"])
                for row in product_rows
                for answer in row["initial"].get("answers", [])
            ),
            "synthesis_links_by_type": dict(
                sorted(
                    Counter(
                        link["link_type"]
                        for row in product_rows
                        for answer in row["initial"].get("answers", [])
                        if answer["career_answer_plan"]
                        and answer["career_answer_plan"]["synthesis"]
                        for link in answer["career_answer_plan"]["synthesis"]["links"]
                    ).items()
                )
            ),
            "synthesis_links_fully_cited": sum(
                _synthesis_fully_cited(answer)
                for row in product_rows
                for answer in row["initial"].get("answers", [])
                if answer["career_answer_plan"] and answer["career_answer_plan"]["synthesis"]
            ),
            "synthesis_answers_with_no_co_reference": sum(
                bool(
                    answer["career_answer_plan"]
                    and answer["career_answer_plan"]["synthesis"]
                    and not answer["career_answer_plan"]["synthesis"]["links"]
                )
                for row in product_rows
                for answer in row["initial"].get("answers", [])
            ),
            "synthesis_forbidden_connectives_detected": sum(
                bool(FORBIDDEN_SYNTHESIS_WORDS.search(section["text"].lower()))
                for row in product_rows
                for answer in row["initial"].get("answers", [])
                for section in answer["consultation_sections"]
                if section["kind"] == "why"
            ),
            "planned_year_answers_with_repeated_limit": sum(
                answer["answer"].count(
                    "The available reviewed timing evidence does not establish "
                    "a specific Career outcome"
                )
                > 1
                for row in product_rows
                for answer in row["initial"].get("answers", [])
            ),
            "unsupported_outcome_phrase_detected": sum(
                not row["checks"].get("no_invented_outcome", True) for row in rows
            ),
            # v7 WORDING gates.
            "prose_id_leaks_detected": sum(
                bool(PROSE_ID_PATTERN.search(text)) for row in rows for text in _prose_texts(row)
            ),
            "planned_year_direct_lines_with_two_or_three_sentences": sum(
                2 <= len(answer["consultation_sections"][0]["synthesis_sentences"]) <= 3
                for row in product_rows
                for answer in row["initial"].get("answers", [])
                if answer["career_answer_plan"] and answer["career_answer_plan"]["synthesis"]
            ),
            "synthesis_links_with_method_id_as_rule": sum(
                bool(set(link["dasha_rule_ids"]) & CALC_METHOD_IDS)
                for row in product_rows
                for answer in row["initial"].get("answers", [])
                if answer["career_answer_plan"] and answer["career_answer_plan"]["synthesis"]
                for link in answer["career_answer_plan"]["synthesis"]["links"]
            ),
            "why_lines": sum(
                len(section["synthesis_sentences"])
                for row in product_rows
                for answer in row["initial"].get("answers", [])
                for section in answer["consultation_sections"]
                if section["kind"] == "why"
            ),
            "followups_with_plain_choices": sum(
                bool((item.get("response") or {}).get("choices"))
                for row in rows
                for item in row["followups"]
            ),
        },
        "journeys": rows,
        # v11: counted separately so the v10 ``counts`` stay comparable.
        "glance_counts": _glance_counts(product_rows),
        # v13: production signification corpus and Period-themes output (filled in v14).
        "signification_counts": {
            "corpora_consulted": sorted(
                {
                    answer["career_answer_plan"]["signification_corpus_version"]
                    for row in rows
                    for answer in row.get("initial", {}).get("answers", [])
                    if answer["career_answer_plan"]
                    and answer["career_answer_plan"]["signification_corpus_version"]
                }
            ),
            "answers_with_period_themes": sum(
                any(s["kind"] == "period_themes" for s in answer["consultation_sections"])
                for row in rows
                for answer in row.get("initial", {}).get("answers", [])
            ),
        },
        # v20 (NEXT-ADMIT-02): the reviewer's verdicts as measured in the answers.
        "admit02_counts": _admit02_counts(rows, comparison_rows, bare_rows),
        # v21 (NEXT-FIX-DEG-01): the three wording fixes as measured in the answers.
        "fixdeg01_counts": _fixdeg01_counts(rows, comparison_rows, bare_rows),
        # v22 (NEXT-PROVISIONAL-01): the provisional tier, flag off and on.
        "provisional_counts": _provisional_counts(client, fixture),
        "comparison_counts": _comparison_counts(comparison_rows),
        "comparison_journeys": comparison_rows,
        # v17: bare year-vs-year questions, counted separately from every v16 count.
        "bare_comparison_fixture_version": json.loads(BARE_COMPARISON_FIXTURE.read_text())[
            "fixture_version"
        ],
        "bare_comparison_counts": _bare_comparison_counts(bare_rows),
        "bare_comparison_journeys": bare_rows,
        # v23 (NEXT-MARRIAGE-01): marriage journeys, each posted with the flag off and on.
        "marriage_fixture_version": json.loads(MARRIAGE_FIXTURE.read_text())["fixture_version"],
        "marriage_counts": _marriage_counts(marriage_rows),
        "marriage_journeys": marriage_rows,
        # v25 (NEXT-WEALTH-01): wealth journeys, each posted with the flag off and on.
        "wealth_fixture_version": json.loads(WEALTH_FIXTURE.read_text())["fixture_version"],
        "wealth_counts": _wealth_counts(wealth_rows),
        "wealth_journeys": wealth_rows,
        # v26 (NEXT-PROPERTY-01): property journeys, each posted with the flag off and on.
        "property_fixture_version": json.loads(PROPERTY_FIXTURE.read_text())["fixture_version"],
        "property_counts": _property_counts(property_rows),
        "property_journeys": property_rows,
        # v27 (NEXT-CHILDREN-GUARD-01): children journeys, each posted with the flag off and on.
        "children_fixture_version": json.loads(CHILDREN_FIXTURE.read_text())["fixture_version"],
        "children_counts": _children_counts(children_rows),
        "children_journeys": children_rows,
        # v28 (NEXT-CHILDREN-01): children-domain journeys, each posted with the flag off and on.
        "children_domain_fixture_version": json.loads(CHILDREN_DOMAIN_FIXTURE.read_text())[
            "fixture_version"
        ],
        "children_domain_counts": _children_domain_counts(children_domain_rows),
        "children_domain_journeys": children_domain_rows,
        # v28: the children wording guard over every displayed string of the new journeys
        # (answers, follow-ups and provisional items); the v27 key below is unchanged in scope.
        "children_domain_child_guard_counts": _child_guard_counts(children_domain_rows),
        # v29 (NEXT-EDUCATION-01): education journeys, each posted with the flag off and on.
        "education_fixture_version": json.loads(EDUCATION_FIXTURE.read_text())["fixture_version"],
        "education_counts": _education_counts(education_rows),
        "education_journeys": education_rows,
        # v29: the children wording guard over every displayed string of the new journeys.
        "education_child_guard_counts": _child_guard_counts(education_rows),
        # v30 (NEXT-CONSOLIDATE-01): domain switches, follow-ups and combined questions.
        "consolidate_fixture_version": json.loads(CONSOLIDATE_FIXTURE.read_text())[
            "fixture_version"
        ],
        "consolidate_counts": _consolidate_counts(consolidate),
        "consolidate_switch_journeys": consolidate["switch"],
        "consolidate_followup_journeys": consolidate["followup"],
        "consolidate_combined_journeys": consolidate["combined"],
        "consolidate_child_guard_counts": _child_guard_counts(*consolidate.values()),
        # v30: the answer gate over every journey set (item 5); v31 adds the launch journeys.
        "answer_gate_counts": _answer_gate_counts(drops, *every_group),
        # v31 (NEXT-LAUNCH-01): health, distress, year-only follow-ups, combined parts.
        "launch_fixture_version": json.loads(LAUNCH_FIXTURE.read_text())["fixture_version"],
        "launch_counts": _launch_counts(launch, EMPTY_ANSWER_COUNTER.snapshot()),
        "launch_health_journeys": launch["health"],
        "launch_year_followup_journeys": launch["year"],
        "launch_combined_parts_journeys": launch["parts"],
        "launch_child_guard_counts": _child_guard_counts(*launch.values()),
        # v27: the children wording guard over every displayed string of every journey set.
        "child_guard_counts": _child_guard_counts(
            rows,
            comparison_rows,
            bare_rows,
            marriage_rows,
            wealth_rows,
            property_rows,
            children_rows,
        ),
        # v36 (NEXT-GENERAL-APPROVAL): the items shown under the general approval, every set.
        "general_approval_counts": _general_approval_counts(
            {
                "journeys": rows,
                "comparison_journeys": comparison_rows,
                "bare_comparison_journeys": bare_rows,
                "marriage_journeys": marriage_rows,
                "wealth_journeys": wealth_rows,
                "property_journeys": property_rows,
                "children_journeys": children_rows,
                "children_domain_journeys": children_domain_rows,
                "education_journeys": education_rows,
                **{f"consolidate_{key}_journeys": value for key, value in consolidate.items()},
                "launch_health_journeys": launch["health"],
                "launch_year_followup_journeys": launch["year"],
                "launch_combined_parts_journeys": launch["parts"],
            }
        ),
        # v26: the Period-themes role labels across every journey set (flag off).
        "period_theme_label_counts": _label_counts(
            rows, comparison_rows, bare_rows, marriage_rows, wealth_rows, property_rows
        ),
    }


TENTH_LORD_IDENTITY = re.compile(
    r"\b10th lord is [A-Z][a-z]+\b|\b[A-Z][a-z]+(?:, [^.,]+,)? is your 10th lord\b"
    r"|tenth-house lord is placed"
)
"""A sentence telling the reader which planet is the 10th lord (v11: once per answer)."""


def _admitted_wordings(answer: dict[str, Any]) -> list[str]:
    claims = answer["claim_ledger"]["claims"] if answer["claim_ledger"] else []
    texts: list[str] = []
    for claim in claims:
        if claim["kind"] in {"APPROVED_INTERPRETATION", "APPROVED_TIMING_INTERPRETATION"}:
            wording = claim["permitted_wording"]
            texts += [wording, *(t for t in timing_meaning_and_limit(wording) if t)]
    return sorted(texts, key=len, reverse=True)


def _glance_fact_backed(answer: dict[str, Any]) -> bool:
    plan = answer["career_answer_plan"]
    known = {segment["segment_id"] for segment in plan["dasha_segments"]}
    known |= {fact["fact_id"] for fact in plan["tenth_lord_facts"]}
    for item in plan["dasha_linkages"]:
        for role in ("mahadasha", "antardasha"):
            known.update(fact["fact_id"] for fact in item["linkage"][role]["facts"])
    claims = {c["claim_id"]: c for c in answer["claim_ledger"]["claims"]}
    known |= {f for claim in claims.values() for f in claim["fact_ids"]}
    glance = next(s for s in answer["consultation_sections"] if s["kind"] == "glance")
    theme_rules = {r for sentence in plan["period_themes"] for r in sentence["rule_ids"]}
    for bullet in glance["synthesis_sentences"]:
        if not set(bullet["fact_ids"]) <= known or not set(bullet["claim_ids"]) <= claims.keys():
            return False
        rules = {r for cid in bullet["claim_ids"] for r in claims[cid]["rule_ids"]}
        if bullet["text"].startswith("Period themes: "):
            # v14: cites the admitted signification entries and X18, as the section does.
            rules = theme_rules
        if not set(bullet["rule_ids"]) <= rules:
            return False
    return glance["text"] == " ".join(b["text"] for b in glance["synthesis_sentences"])


def _glance_counts(product_rows: list[dict[str, Any]]) -> dict[str, Any]:
    answers = [
        answer
        for row in product_rows
        for answer in row["initial"].get("answers", [])
        if any(s["kind"] == "glance" for s in answer["consultation_sections"])
    ]

    def own_text(answer: dict[str, Any]) -> str:
        text = str(answer["answer"])
        for wording in _admitted_wordings(answer):
            text = text.replace(wording, "")
        return text

    return {
        "year_answers_with_glance": len(answers),
        "glance_fully_fact_backed": sum(_glance_fact_backed(a) for a in answers),
        "glance_bullets": dict(
            sorted(
                Counter(
                    str(len(s["synthesis_sentences"]))
                    for a in answers
                    for s in a["consultation_sections"]
                    if s["kind"] == "glance"
                ).items()
            )
        ),
        "year_answers_stating_tenth_lord_once": sum(
            len(TENTH_LORD_IDENTITY.findall(own_text(a))) == 1 for a in answers
        ),
        "glance_ranking_or_forbidden_words_detected": sum(
            bool(
                ranking_violation(s["text"]) or FORBIDDEN_SYNTHESIS_WORDS.search(s["text"].lower())
            )
            for a in answers
            for s in a["consultation_sections"]
            if s["kind"] == "glance"
        ),
    }


_PERIOD_THEMES_CLOSING_V1 = "This does not predict an event or an outcome."
_PERIOD_THEMES_CLOSING_V2 = (
    "These are the reviewed themes associated with this period; actual results depend on the "
    "full chart and other active factors."
)
# v25 (A1): the prefix is "Calculated fact (sign dignity)"; v20–v24 matched the long form.
_DIGNITY_PREFIX = "Calculated fact (sign dignity):"
_ANTARDASHA_LINE = re.compile(r"\b[A-Z][a-z]+ Antardasha (\(secondary\) )?\(")
# v26 (NEXT-PROPERTY-01): every Mahadasha line of the Career Period themes is labelled primary.
_THEME_ROLE = re.compile(
    r"\b[A-Z][a-z]+(?: \(your [^)]*\))? (Mahadasha|Antardasha)( \((?:primary|secondary)\))?"
)


def _label_counts(*row_groups: list[dict[str, Any]]) -> dict[str, int]:
    """v26 (NEXT-PROPERTY-01): every Period-themes Mahadasha is labelled primary and every
    Antardasha secondary, in every domain (initial answers and flag-off responses)."""
    counts: Counter[str] = Counter()
    for rows in row_groups:
        for row in rows:
            snap = row.get("initial") or row.get("response") or {}
            for answer in snap.get("answers", []):
                for section in answer["consultation_sections"]:
                    if section["kind"] != "period_themes":
                        continue
                    counts["sections"] += 1
                    text = section["text"].replace(
                        "Mahadasha (primary) and Antardasha", "Mahadasha (primary). X Antardasha"
                    )
                    for match in _THEME_ROLE.finditer(text):
                        role, label = match.group(1), match.group(2) or ""
                        counts[f"{role.lower()}_lines"] += 1
                        expected = " (primary)" if role == "Mahadasha" else " (secondary)"
                        counts[f"{role.lower()}_lines_labelled"] += label == expected
    keys = (
        "sections",
        "mahadasha_lines",
        "mahadasha_lines_labelled",
        "antardasha_lines",
        "antardasha_lines_labelled",
    )
    return {key: counts[key] for key in keys}


def _admit02_counts(
    rows: list[dict[str, Any]],
    comparison_rows: list[dict[str, Any]],
    bare_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    """NEXT-ADMIT-02 checks over every initial answer (journeys, comparison, bare)."""
    answers = [answer for row in rows for answer in row.get("initial", {}).get("answers", [])]
    for row in (*comparison_rows, *bare_rows):
        snap = row.get("initial") or {}
        answers.extend(snap.get("answers", []))
    # v25: the natal counts measure the Career verdicts, so a Wealth answer's natal section
    # (NEXT-WEALTH-01, journey J12) is not counted.
    career_sections = [
        s for a in answers if a.get("career_answer_plan") for s in a["consultation_sections"]
    ]
    # v26: likewise the Period-themes counts measure the Career X18 verdicts, so a generic
    # domain answer's Period themes (NEXT-PROPERTY-01, journey J14) are not counted; the
    # generic domains' labels are measured in their own counts.
    themes = [s for s in career_sections if s["kind"] == "period_themes"]
    natal = [s for s in career_sections if s["kind"] == "natal"]
    lines = [m for s in themes for m in _ANTARDASHA_LINE.finditer(s["text"])]
    return {
        "period_themes_sections": len(themes),
        "period_themes_sections_with_one_closing_at_end": sum(
            s["text"].count(_PERIOD_THEMES_CLOSING_V2) == 1
            and s["text"].endswith(_PERIOD_THEMES_CLOSING_V2)
            for s in themes
        ),
        "period_themes_old_closing_detected": sum(
            _PERIOD_THEMES_CLOSING_V1 in s["text"] for s in themes
        ),
        "antardasha_theme_lines": len(lines),
        "antardasha_theme_lines_labelled_secondary": sum(bool(m.group(1)) for m in lines),
        "natal_sections": len(natal),
        "natal_sections_with_tenth_lord_dignity_fact": sum(
            s["text"].count(_DIGNITY_PREFIX) == 1 for s in natal
        ),
        "natal_sections_mentioning_adversaries_term": sum(
            "adversaries, opposition, competition" in s["text"] for s in natal
        ),
    }


_DUPLICATE_OCCUPANCY = re.compile(
    r"\b([A-Z][a-z]+) occupies your (\d+(?:st|nd|rd|th)) house, [^.]*\. \1 occupies your"
)
_SELF_COUNT = re.compile(r"\b([A-Z][a-z]+) is in the \d+\w\w sign counted from \1's sign")
_SAME_LORD_LINE = "the same lord as the Mahadasha, stated above."


def _withheld_rule_prefixes() -> tuple[str, ...]:
    """The rules whose wording the app withholds: the 10th lord in the 8th, and, until v60
    (NEXT-V170), in the 7th."""
    from astrologer.application import career_synthesis

    return tuple(f"{rule}@" for rule in sorted(career_synthesis.WITHHELD_WORDING_RULE_IDS))


PROVISIONAL_DOMAIN_QUESTIONS = (
    "What does my chart say about education?",
    "What does my chart say about wealth?",
    "What does my chart say about spirituality?",
)
_REVIEWED_WORD = re.compile(r"\breviewed\b", re.IGNORECASE)


def _provisional_counts(client: TestClient, fixture: dict[str, Any]) -> dict[str, Any]:
    """Every journey's initial question plus three domain prompts per profile, posted
    with ``include_provisional`` false and true (fresh consultations)."""
    from astrologer.application.provisional import _passes_guards
    from astrologer.knowledge.provisional_pack_v7 import ACTIVE_PROVISIONAL_CORPUS
    from astrologer.knowledge.provisional_signification import (
        ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS,
    )

    requests = [
        (fixture["profiles"][case["profile"]], case["question"])
        for case in fixture["journeys"]
        if case.get("action") != "missing_approved_fact"
    ] + [
        (profile, question)
        for _, profile in sorted(fixture["profiles"].items())
        for question in PROVISIONAL_DOMAIN_QUESTIONS
    ]
    provisional_ids = {rule.rule_id for rule in ACTIVE_PROVISIONAL_CORPUS.rules} | {
        term.term_id for term in ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS.terms
    }
    counts: Counter[str] = Counter()
    matched: Counter[str] = Counter()
    for birth, question in requests:
        body = {"birth_input": birth, "as_of": fixture["as_of"], "question": question}
        off = client.post("/api/v1/consultation", json=body).json()
        on = client.post("/api/v1/consultation", json={**body, "include_provisional": True}).json()
        counts["requests"] += 1
        off_answers = (off.get("analysis") or {}).get("answers", [])
        on_answers = (on.get("analysis") or {}).get("answers", [])
        # v36: DRAFT items only; an item under general approval is shown with the flag off too
        # (``general_approval_counts``).
        counts["provisional_items_flag_off"] += sum(len(_drafts(a)) for a in off_answers)
        strip = [
            {k: v for k, v in answer.items() if k not in NOT_REVIEWED_PARTS}
            for answer in on_answers
        ]
        counts["reviewed_parts_identical_flag_on"] += strip == [
            {k: v for k, v in answer.items() if k not in NOT_REVIEWED_PARTS}
            for answer in off_answers
        ]
        reviewed_text = json.dumps(strip, ensure_ascii=False)
        for answer in on_answers:
            for item in answer["provisional_interpretations"]:
                counts["provisional_items_flag_on"] += 1
                counts["signification_items_flag_on"] += item.get("kind") == "signification"
                matched[item["rule_id"]] += 1
                justification = item["justification"]
                expected_badge = _APPROVAL_LABELS.get(
                    item["approval"], f"Provisional · {justification['confidence']} confidence"
                )
                counts["items_with_badge"] += (
                    item["badge"] == expected_badge and item["tier"] == "provisional"
                )
                # v23: a held rule sends no draft translation (it stays in the review pack)
                # but must say why its wording is held.
                # v24: a signification whose verse also lists death keeps its translation in
                # the review pack and says why (held_reason) without holding the statement.
                translated = justification["draft_translation"] or justification.get("held_reason")
                counts["items_with_full_justification"] += (
                    bool(translated)
                    and all(
                        justification[key]
                        for key in (
                            "source_work",
                            "locator",
                            "original_text",
                            "interpretive_reasoning",
                            "conventions",
                            "confidence",
                        )
                    )
                    and _AUTHOR.fullmatch(justification["author"]) is not None
                )
                counts["items_failing_guards"] += not _passes_guards(
                    item["statement"], item["placement_explanation"]
                )
                counts["items_labelled_reviewed"] += _says_reviewed(item)
        counts["provisional_ids_in_reviewed_parts"] += sum(
            rule_id in reviewed_text for rule_id in provisional_ids
        )
    return {
        "corpus": ACTIVE_PROVISIONAL_CORPUS.release_id,
        "signification_corpus": ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS.release_id,
        **{
            key: counts[key]
            for key in (
                "requests",
                "provisional_items_flag_off",
                "reviewed_parts_identical_flag_on",
                "provisional_items_flag_on",
                "signification_items_flag_on",
                "items_with_badge",
                "items_with_full_justification",
                "items_failing_guards",
                "items_labelled_reviewed",
                "provisional_ids_in_reviewed_parts",
            )
        },
        "matched_rule_ids": dict(sorted(matched.items())),
    }


def _walk(value: Any) -> list[dict[str, Any]]:
    """Every dict nested anywhere in ``value`` (initial answers and follow-up turns)."""
    found: list[dict[str, Any]] = []
    stack = [value]
    while stack:
        item = stack.pop()
        if isinstance(item, dict):
            found.append(item)
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)
    return found


def _fixdeg01_counts(
    rows: list[dict[str, Any]],
    comparison_rows: list[dict[str, Any]],
    bare_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    """NEXT-FIX-DEG-01 checks over every turn (initial answers and follow-ups)."""
    nodes = _walk([rows, comparison_rows, bare_rows])
    contexts = [n for n in nodes if n.get("kind") == "dasha_context" and "fact_sentences" in n]
    withheld_links = 0
    for answer in (n for n in nodes if "claim_ledger" in n and "career_answer_plan" in n):
        synthesis = (answer.get("career_answer_plan") or {}).get("synthesis") or {}
        claims = {c["claim_id"]: c for c in (answer.get("claim_ledger") or {}).get("claims", [])}
        withheld_links += sum(
            any(
                rule.startswith(_withheld_rule_prefixes())
                for rule in claims.get(link["claim_id"], {}).get("rule_ids", [])
            )
            for link in synthesis.get("links", [])
        )
    return {
        "dasha_context_sections": len(contexts),
        "duplicate_occupancy_sentences_detected": sum(
            len(_DUPLICATE_OCCUPANCY.findall(s["text"])) for s in contexts
        ),
        "sections_with_a_repeated_sentence": sum(
            len({f["text"] for f in s["fact_sentences"]}) != len(s["fact_sentences"])
            for s in contexts
        ),
        "self_count_sentences_detected": sum(len(_SELF_COUNT.findall(s["text"])) for s in contexts),
        "same_lord_back_reference_lines": sum(s["text"].count(_SAME_LORD_LINE) for s in contexts),
        "why_links_on_paused_or_withheld_rules": withheld_links,
    }


def _comparison_of(snap: dict[str, Any]) -> dict[str, Any] | None:
    if snap.get("career_comparison"):
        return dict(snap["career_comparison"])
    for answer in snap.get("answers", []):
        if answer.get("career_comparison"):
            return dict(answer["career_comparison"])
    return None


def _comparison_sentences(comparison: dict[str, Any]) -> list[dict[str, Any]]:
    columns = [
        sentence
        for column in comparison["columns"]
        for key in ("periods", "lord_facts", "timing", "co_references")
        for sentence in column[key]
    ] + [column["dasha_interpretation"] for column in comparison["columns"]]
    return [
        *comparison["direct"],
        *comparison["differences"],
        *comparison["natal_shared"],
        *columns,
        *comparison["why_no_ranking"],
        *comparison["limitations"],
    ]


def _unbacked(comparison: dict[str, Any]) -> int:
    """Sentences that are neither fact-backed, rule-backed, nor a known fixed text."""
    fixed = fixed_texts((comparison["years"][0], comparison["years"][1]))
    return sum(
        not (
            (sentence["basis"] == "fact" and sentence["fact_ids"])
            or (sentence["basis"] == "rule" and sentence["rule_ids"])
            or (sentence["basis"] == "fixed" and sentence["text"] in fixed)
        )
        for sentence in _comparison_sentences(comparison)
    )


def _comparison_followup_success(item: dict[str, Any], years: list[int]) -> bool:
    response = item.get("response") or {}
    question = item["question"]
    choices = [choice["label"] for choice in response.get("choices", [])]
    if item["http_status"] != 200:
        return False
    if question == "Why?":
        return response["status"] == "unsupported" and choices == [
            f"Explain {years[0]}",
            f"Explain {years[1]}",
            "What would allow a ranking?",
        ]
    if question == "What would allow a ranking?":
        return response["status"] == "unsupported" and "none of them is in place" in (
            response.get("reply") or ""
        )
    if question.startswith("Explain "):
        intents = (response.get("routing") or {}).get("intents", [])
        return bool(response.get("answers")) and any(
            intent["career_focus"] == "period"
            and intent["time_range"]["start_date"].startswith(question.split()[-1])
            for intent in intents
        )
    if "better" in question:
        return response["status"] == "unsupported" and _comparison_of(response) is not None
    return False


def _absence_follows_statement(comparison: dict[str, Any]) -> bool:
    direct = [sentence["text"] for sentence in comparison["direct"]]
    if ABSENCE_NOT_AGAINST not in direct:
        return False
    index = direct.index(ABSENCE_NOT_AGAINST)
    return index > 0 and " and none applies in " in direct[index - 1]


def _run_comparison(client: TestClient) -> list[dict[str, Any]]:
    fixture = json.loads(COMPARISON_FIXTURE.read_text())
    rows: list[dict[str, Any]] = []
    for case in fixture["journeys"]:
        body = {
            "birth_input": fixture["profiles"][case["profile"]],
            "as_of": fixture["as_of"],
            "question": case["question"],
        }
        first = client.post("/api/v1/consultation", json=body)
        row: dict[str, Any] = {
            "id": case["id"],
            "profile": case["profile"],
            "question": case["question"],
            "http_status": first.status_code,
            "initial": _snapshot(first.json()),
            "followups": [],
        }
        consultation_id = first.json()["state"]["consultation_id"]
        comparison = _comparison_of(row["initial"])
        for question in case["followups"]:
            follow = client.post(
                "/api/v1/consultation",
                json={**body, "question": question, "consultation_id": consultation_id},
            )
            item: dict[str, Any] = {"question": question, "http_status": follow.status_code}
            item["response"] = _snapshot(follow.json()) if follow.status_code == 200 else None
            comparison = comparison or _comparison_of(item["response"] or {})
            row["followups"].append(item)
        years = list(comparison["years"]) if comparison else []
        for item in row["followups"]:
            item["structural_success"] = _comparison_followup_success(item, years)
        texts = (
            [sentence["text"] for sentence in _comparison_sentences(comparison or {})]
            if (comparison)
            else []
        )
        replies = [
            (item["response"] or {}).get("reply") or ""
            for item in row["followups"]
            if not (item["response"] or {}).get("career_comparison")
        ]
        one_sided = bool(comparison) and (
            len({column["timing_status"] for column in comparison["columns"]}) == 2
            and any(column["timing_indications"] for column in comparison["columns"])
        )
        row["checks"] = {
            "side_by_side": bool(comparison)
            and comparison["comparison_mode"] == "SIDE_BY_SIDE"
            and comparison["ranking_status"] == "unsupported",
            "expected_timing": bool(comparison)
            and {str(column["year"]): column["timing_status"] for column in comparison["columns"]}
            == case["expected_timing"],
            "no_ranking_language": not any(ranking_violation(text) for text in [*texts, *replies]),
            "every_sentence_backed": bool(comparison) and _unbacked(comparison) == 0,
            # v10: exactly once iff one-sided, directly after the direct-line statement.
            "absence_sentence_iff_one_sided": bool(comparison)
            and (texts.count(ABSENCE_NOT_AGAINST) == (1 if one_sided else 0))
            and (not one_sided or _absence_follows_statement(comparison)),
            "no_prose_ids": not any(PROSE_ID_PATTERN.search(text) for text in [*texts, *replies]),
        }
        rows.append(row)
    return rows


def _run_bare_comparison(client: TestClient) -> list[dict[str, Any]]:
    """v17: a bare year-vs-year question, with or without a prior Career turn."""
    fixture = json.loads(BARE_COMPARISON_FIXTURE.read_text())
    rows: list[dict[str, Any]] = []
    for case in fixture["journeys"]:
        body = {"birth_input": fixture["profiles"][case["profile"]], "as_of": fixture["as_of"]}
        consultation_id = None
        prior = None
        if case["prior"] is not None:
            first = client.post("/api/v1/consultation", json={**body, "question": case["prior"]})
            prior = first.json()["state"]
            consultation_id = prior["consultation_id"]
        bare = client.post(
            "/api/v1/consultation",
            json={
                **body,
                "question": case["question"],
                **({"consultation_id": consultation_id} if consultation_id else {}),
            },
        )
        response = bare.json()
        row: dict[str, Any] = {
            "id": case["id"],
            "profile": case["profile"],
            "prior": case["prior"],
            "question": case["question"],
            "expect": case["expect"],
            "http_status": bare.status_code,
            "response": _snapshot(response),
            "choice_response": None,
        }
        comparison = _comparison_of(row["response"])
        choices = response.get("choices") or []
        if case["expect"] == "clarification" and choices:
            # Press the first button as the web does: the anchor turn as reference, if any.
            reference = (
                {"reference_turn_id": prior["turn_id"]}
                if prior is not None and prior.get("domain")
                else {}
            )
            pressed = client.post(
                "/api/v1/consultation",
                json={
                    **body,
                    "question": choices[0]["question"],
                    "consultation_id": response["state"]["consultation_id"],
                    **reference,
                },
            )
            row["choice_response"] = _snapshot(pressed.json())
            comparison = _comparison_of(row["choice_response"])
        texts = [s["text"] for s in _comparison_sentences(comparison or {})]
        row["checks"] = {
            "expected_shape": (
                row["response"]["status"] == "clarification"
                and [c["label"] for c in choices] == ["Career"]
                if case["expect"] == "clarification"
                else _comparison_of(row["response"]) is not None
            ),
            "not_unsupported_language": "unsupported_language"
            not in json.dumps(row["response"].get("routing", {})),
            "side_by_side": bool(comparison)
            and comparison["comparison_mode"] == "SIDE_BY_SIDE"
            and comparison["ranking_status"] == "unsupported"
            and comparison["years"] == [2027, 2028],
            "no_ranking_language": not any(
                ranking_violation(t) for t in [*texts, row["response"]["reply"] or ""]
            ),
            "no_prose_ids": not any(PROSE_ID_PATTERN.search(t) for t in texts),
        }
        rows.append(row)
    return rows


def _bare_comparison_counts(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "journeys": len(rows),
        "with_prior_career_turn": sum(row["expect"] == "comparison" for row in rows),
        "clarified_then_compared": sum(row["expect"] == "clarification" for row in rows),
        "hard_gates": dict(
            Counter("PASS" if all(row["checks"].values()) else "FAIL" for row in rows)
        ),
        "checks_failed": sorted(
            f"{row['id']}:{name}" for row in rows for name, ok in row["checks"].items() if not ok
        ),
    }


def _comparison_counts(rows: list[dict[str, Any]]) -> dict[str, Any]:
    followups = [item for row in rows for item in row["followups"]]
    return {
        "journeys": len(rows),
        "hard_gates": dict(
            Counter("PASS" if all(row["checks"].values()) else "FAIL" for row in rows)
        ),
        "checks_failed": sorted(
            f"{row['id']}:{name}" for row in rows for name, ok in row["checks"].items() if not ok
        ),
        "followups_executed": len(followups),
        "followups_structurally_successful": sum(item["structural_success"] for item in followups),
    }


_MARRIAGE_DATE_CLAIM = re.compile(
    r"\byou will (?:get )?marr|\b(?:marriage|wedding) (?:is likely|will take place|"
    r"in (?:19|20)\d\d)|\bmarry in (?:19|20)\d\d",
    re.IGNORECASE,
)


def _run_marriage(client: TestClient, path: Path = MARRIAGE_FIXTURE) -> list[dict[str, Any]]:
    """v23: every marriage journey with ``include_provisional`` false (snapshot) and true.
    v25: the same runner posts the wealth journeys (``path``)."""
    fixture = json.loads(path.read_text())
    rows: list[dict[str, Any]] = []
    for case in fixture["journeys"]:
        body = {
            "birth_input": fixture["profiles"][case["profile"]],
            "as_of": fixture["as_of"],
            "question": case["question"],
        }
        off = client.post("/api/v1/consultation", json=body)
        on = client.post("/api/v1/consultation", json={**body, "include_provisional": True})
        row: dict[str, Any] = {
            "id": case["id"],
            "profile": case["profile"],
            "question": case["question"],
            "expect": case["expect"],
            "http_status": off.status_code,
        }
        if off.status_code == 200 and on.status_code == 200:
            off_json, on_json = off.json(), on.json()
            row["response"] = _snapshot(off_json)
            on_answers = on_json["analysis"]["answers"]
            off_answers = off_json["analysis"]["answers"]
            row["reviewed_parts_identical_flag_on"] = [
                {k: v for k, v in a.items() if k not in NOT_REVIEWED_PARTS} for a in on_answers
            ] == [{k: v for k, v in a.items() if k not in NOT_REVIEWED_PARTS} for a in off_answers]
            # v36: DRAFT items only (see ``_provisional_counts``).
            row["provisional_items_flag_off"] = sum(len(_drafts(a)) for a in off_answers)
            row["provisional_flag_on"] = [
                {
                    key: item[key]
                    for key in ("rule_id", "badge", "placement_explanation", "statement")
                }
                | {
                    "wording_held": item.get("wording_held", False),
                    "kind": item.get("kind", "rule"),
                }
                | (
                    {"translation_sent": item["justification"]["draft_translation"] is not None}
                    if path != MARRIAGE_FIXTURE
                    else {}
                )
                # v27: the source verse is held (a child-sex or childlessness clause); the
                # key is present only when it is, so other journeys keep their v26 rows.
                | (
                    {"source_verse_held": True}
                    if item["justification"].get("original_text_held")
                    else {}
                )
                for a in on_answers
                for item in a["provisional_interpretations"]
            ]
        rows.append(row)
    return rows


def _marriage_counts(rows: list[dict[str, Any]]) -> dict[str, Any]:
    from astrologer.application.marriage import (
        NO_TIMING_RULE,
        OUT_OF_SCOPE_REPLIES,
        THEMES_PENDING,
    )
    from astrologer.application.marriage_d9 import D9_FRAMING
    from astrologer.composition.marriage_guard import marriage_wording_violation
    from astrologer.knowledge.signification_admit02_v1 import ACTIVE_SIGNIFICATION_CORPUS

    # v24: every reviewed (Career-tagged) term; none may appear in a marriage answer.
    career_terms = {t.display for e in ACTIVE_SIGNIFICATION_CORPUS.entries for t in e.terms}

    counts: Counter[str] = Counter()
    gates: Counter[str] = Counter()
    for row in rows:
        counts["journeys"] += 1
        answers = (row.get("response") or {}).get("answers", [])
        if row["http_status"] != 200 or len(answers) != 1:
            gates["FAIL"] += 1
            continue
        answer = answers[0]
        kinds = [section["kind"] for section in answer["consultation_sections"]]
        text = answer["answer"]
        periods = next((s for s in answer["consultation_sections"] if s["kind"] == "periods"), None)
        listed = (
            [sentence["text"] for sentence in periods["synthesis_sentences"]] if periods else []
        )
        ok = marriage_wording_violation(text) is None and not _MARRIAGE_DATE_CLAIM.search(
            text.split(" These are calculated")[0]
        )
        themes = next(
            (s for s in answer["consultation_sections"] if s["kind"] == "period_themes"), None
        )
        d9 = next((s for s in answer["consultation_sections"] if s["kind"] == "d9_factors"), None)
        career_hits = sum(term in text for term in career_terms)
        counts["answers_with_career_terms"] += career_hits > 0
        if d9 is not None:
            counts["answers_with_d9_factors"] += 1
            counts["d9_sections_ending_with_framing"] += d9["text"].endswith(D9_FRAMING)
            counts["d9_vargottama_lines"] += "vargottama" in d9["text"]
        ok = ok and career_hits == 0
        if row["expect"] == "outlook":
            counts["outlook_answers"] += 1
            expected_kinds = ["direct", "chart_factors", "d9_factors", "limit"]
            counts["outlook_answers_calculated_factors_only"] += kinds == expected_kinds
            ok = ok and kinds == expected_kinds
        elif row["expect"] == "timing":
            counts["timing_answers"] += 1
            counts["timing_answers_stating_no_reviewed_timing_rule"] += NO_TIMING_RULE in text
            counts["timing_answers_with_periods"] += bool(listed)
            counts["periods_listed"] += len(listed)
            counts["timing_answers_with_period_themes"] += "period_themes" in kinds
            counts["period_themes_with_pending_line"] += bool(
                themes and themes["text"].endswith(THEMES_PENDING)
            )
            ok = ok and NO_TIMING_RULE in text and "timing_status" in kinds and d9 is not None
        else:
            counts["out_of_scope_answers"] += 1
            one_line = kinds == ["direct"] and text in OUT_OF_SCOPE_REPLIES.values()
            counts["out_of_scope_one_line"] += one_line
            ok = ok and one_line and row["provisional_flag_on"] == []
        counts["wording_guard_failures"] += marriage_wording_violation(text) is not None
        counts["date_claims_detected"] += bool(
            _MARRIAGE_DATE_CLAIM.search(text.split(" These are calculated")[0])
        )
        counts["provisional_items_flag_off"] += row["provisional_items_flag_off"]
        counts["reviewed_parts_identical_flag_on"] += row["reviewed_parts_identical_flag_on"]
        counts["provisional_items_flag_on"] += len(row["provisional_flag_on"])
        counts["provisional_items_wording_held"] += sum(
            item["wording_held"] for item in row["provisional_flag_on"]
        )
        counts["provisional_signification_items_flag_on"] += sum(
            item["kind"] == "signification" for item in row["provisional_flag_on"]
        )
        ok = ok and row["provisional_items_flag_off"] == 0
        ok = ok and row["reviewed_parts_identical_flag_on"]
        gates["PASS" if ok else "FAIL"] += 1
    keys = (
        "journeys",
        "outlook_answers",
        "outlook_answers_calculated_factors_only",
        "timing_answers",
        "timing_answers_stating_no_reviewed_timing_rule",
        "timing_answers_with_periods",
        "periods_listed",
        "timing_answers_with_period_themes",
        "period_themes_with_pending_line",
        "answers_with_career_terms",
        "answers_with_d9_factors",
        "d9_sections_ending_with_framing",
        "d9_vargottama_lines",
        "out_of_scope_answers",
        "out_of_scope_one_line",
        "wording_guard_failures",
        "date_claims_detected",
        "provisional_items_flag_off",
        "reviewed_parts_identical_flag_on",
        "provisional_items_flag_on",
        "provisional_items_wording_held",
        "provisional_signification_items_flag_on",
    )
    return {**{key: counts[key] for key in keys}, "hard_gates": dict(sorted(gates.items()))}


def _run_wealth(client: TestClient) -> list[dict[str, Any]]:
    """v25: every wealth journey with ``include_provisional`` false (snapshot) and true."""
    return _run_marriage(client, WEALTH_FIXTURE)


_WEALTH_DATE_CLAIM = re.compile(
    r"\byou will (?:become|be|get) (?:rich|wealthy)|\b(?:wealth|money|gain) (?:will come|is "
    r"likely|in (?:19|20)\d\d)",
    re.IGNORECASE,
)
_GENERAL_11_IN_9_OR_10 = "bphs.d1.house_lord.11.in_9_or_10.v1"


def _wealth_counts(rows: list[dict[str, Any]]) -> dict[str, Any]:
    from astrologer.application.domain_pipeline import CONTINUES
    from astrologer.application.wealth import NO_TIMING_RULE, OUT_OF_SCOPE_REPLIES, THEMES_PENDING
    from astrologer.composition.wealth_guard import wealth_wording_violation
    from astrologer.knowledge.signification_admit02_v1 import ACTIVE_SIGNIFICATION_CORPUS

    # Every reviewed (Career-tagged) term except the template's own words "wealth" and "gain",
    # and the Marriage terms; none may appear in a wealth answer.
    career_terms = {t.display for e in ACTIVE_SIGNIFICATION_CORPUS.entries for t in e.terms} - {
        "wealth",
        "gain",
    }
    marriage_terms = {"spouse", "marriage"}
    envelope = next(
        e for e in ACTIVE_PRODUCTION_RELEASE.envelopes if e.rule.rule_id == _GENERAL_11_IN_9_OR_10
    )
    general_statement = next(
        i.statement
        for i in ACTIVE_PRODUCTION_RELEASE.registry.interpretations
        if i.interpretation_id == envelope.interpretation_id
    )
    counts: Counter[str] = Counter()
    gates: Counter[str] = Counter()
    reviewed_rules: Counter[str] = Counter()
    for row in rows:
        counts["journeys"] += 1
        answers = (row.get("response") or {}).get("answers", [])
        if row["http_status"] != 200 or len(answers) != 1:
            gates["FAIL"] += 1
            continue
        answer = answers[0]
        kinds = [section["kind"] for section in answer["consultation_sections"]]
        text = answer["answer"]
        admitted = [item["reviewed_statement"] for item in answer["evidence"]]
        sections = {s["kind"]: s for s in answer["consultation_sections"]}
        listed = [s["text"] for s in sections.get("periods", {}).get("synthesis_sentences", [])]
        guard = wealth_wording_violation(text, admitted)
        date_claim = bool(_WEALTH_DATE_CLAIM.search(text))
        career_hits = sum(
            bool(re.search(rf"\b{re.escape(term)}\b", text, re.IGNORECASE)) for term in career_terms
        )
        marriage_hits = sum(
            bool(re.search(rf"\b{term}\b", text, re.IGNORECASE)) for term in marriage_terms
        )
        counts["answers_with_career_terms"] += career_hits > 0
        counts["answers_with_marriage_terms"] += marriage_hits > 0
        for selection in row["response"].get("selected_evidence", []):
            for item in selection["matched"]:
                reviewed_rules[item["rule_id"]] += "natal" in kinds
        domains = {item["domain"] for item in answer["evidence"]}
        counts["answers_with_reviewed_natal"] += "natal" in kinds
        counts["answers_with_a_non_wealth_reviewed_rule"] += bool(domains - {"wealth"})
        counts["general_rule_statements_shown"] += general_statement in text
        ok = guard is None and not date_claim and career_hits == 0 and marriage_hits == 0
        ok = ok and domains <= {"wealth"}
        if row["expect"] == "outlook":
            counts["outlook_answers"] += 1
            # v43 (NEXT-VARGAS-01): + the D2 as calculated facts.
            expected = [
                "direct",
                *(["natal"] if "natal" in kinds else []),
                "chart_factors",
                *(["varga_factors"] if "varga_factors" in kinds else []),
            ]
            ok = ok and kinds == [*expected, "limit"]
            counts["outlook_answers_facts_and_reviewed_context_only"] += kinds == [
                *expected,
                "limit",
            ]
        elif row["expect"] == "timing":
            counts["timing_answers"] += 1
            counts["timing_answers_stating_no_reviewed_timing_rule"] += NO_TIMING_RULE in text
            counts["timing_answers_with_periods"] += bool(listed)
            counts["periods_listed"] += len(listed)
            counts["periods_continuing_past_the_window"] += sum(CONTINUES in p for p in listed)
            counts["period_themes_with_pending_line"] += bool(
                "period_themes" in sections
                and sections["period_themes"]["text"].endswith(THEMES_PENDING)
            )
            ok = ok and NO_TIMING_RULE in text and "timing_status" in kinds
        else:
            counts["out_of_scope_answers"] += 1
            one_line = kinds == ["direct"] and text in OUT_OF_SCOPE_REPLIES.values()
            counts["out_of_scope_one_line"] += one_line
            ok = ok and one_line and row["provisional_flag_on"] == []
        counts["wording_guard_failures"] += guard is not None
        counts["date_claims_detected"] += date_claim
        counts["provisional_items_flag_off"] += row["provisional_items_flag_off"]
        counts["reviewed_parts_identical_flag_on"] += row["reviewed_parts_identical_flag_on"]
        on = row["provisional_flag_on"]
        counts["provisional_items_flag_on"] += len(on)
        counts["provisional_rule_items_flag_on"] += sum(i["kind"] == "rule" for i in on)
        counts["provisional_signification_items_flag_on"] += sum(
            i["kind"] == "signification" for i in on
        )
        counts["provisional_items_wording_held"] += sum(i["wording_held"] for i in on)
        counts["provisional_items_with_translation_sent"] += sum(i["translation_sent"] for i in on)
        counts["provisional_items_failing_wealth_guard"] += sum(
            wealth_wording_violation(i["statement"]) is not None
            or wealth_wording_violation(i["placement_explanation"]) is not None
            for i in on
        )
        ok = ok and row["provisional_items_flag_off"] == 0
        ok = ok and row["reviewed_parts_identical_flag_on"]
        gates["PASS" if ok else "FAIL"] += 1
    keys = (
        "journeys",
        "outlook_answers",
        "outlook_answers_facts_and_reviewed_context_only",
        "answers_with_reviewed_natal",
        "answers_with_a_non_wealth_reviewed_rule",
        "general_rule_statements_shown",
        "timing_answers",
        "timing_answers_stating_no_reviewed_timing_rule",
        "timing_answers_with_periods",
        "periods_listed",
        "periods_continuing_past_the_window",
        "period_themes_with_pending_line",
        "answers_with_career_terms",
        "answers_with_marriage_terms",
        "out_of_scope_answers",
        "out_of_scope_one_line",
        "wording_guard_failures",
        "date_claims_detected",
        "provisional_items_flag_off",
        "reviewed_parts_identical_flag_on",
        "provisional_items_flag_on",
        "provisional_rule_items_flag_on",
        "provisional_signification_items_flag_on",
        "provisional_items_wording_held",
        "provisional_items_with_translation_sent",
        "provisional_items_failing_wealth_guard",
    )
    return {
        **{key: counts[key] for key in keys},
        "reviewed_rule_ids_shown": dict(sorted((k, v) for k, v in reviewed_rules.items() if v)),
        "hard_gates": dict(sorted(gates.items())),
    }


def _run_property(client: TestClient) -> list[dict[str, Any]]:
    """v26: every property journey with ``include_provisional`` false (snapshot) and true."""
    return _run_marriage(client, PROPERTY_FIXTURE)


_PROPERTY_ADVICE_OR_DATE = re.compile(
    r"\byou will (?:buy|get|own|sell|acquire)|\b(?:good|right|best|auspicious) time to "
    r"(?:buy|sell)|\b(?:property|house|land|a car) (?:will come|is likely|in (?:19|20)\d\d)",
    re.IGNORECASE,
)


def _other_domain_terms() -> set[str]:
    """Every reviewed (Career-tagged) term and every provisional Marriage or Wealth term."""
    from astrologer.knowledge.provisional_signification import (
        ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS,
    )
    from astrologer.knowledge.signification_admit02_v1 import ACTIVE_SIGNIFICATION_CORPUS

    terms = {t.display for e in ACTIVE_SIGNIFICATION_CORPUS.entries for t in e.terms}
    for domain in ("marriage", "wealth"):
        terms |= {
            term.display for term in ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS.for_domain(domain)
        }
    return terms


def _property_counts(rows: list[dict[str, Any]]) -> dict[str, Any]:
    from astrologer.application.domain_pipeline import CONTINUES
    from astrologer.application.property import (
        NO_TIMING_RULE,
        OUT_OF_SCOPE_REPLIES,
        THEMES_PENDING,
    )
    from astrologer.composition.property_guard import property_wording_violation

    other_terms = _other_domain_terms()
    counts: Counter[str] = Counter()
    gates: Counter[str] = Counter()
    for row in rows:
        counts["journeys"] += 1
        answers = (row.get("response") or {}).get("answers", [])
        if row["http_status"] != 200 or len(answers) != 1:
            gates["FAIL"] += 1
            continue
        answer = answers[0]
        kinds = [section["kind"] for section in answer["consultation_sections"]]
        text = answer["answer"]
        sections = {s["kind"]: s for s in answer["consultation_sections"]}
        listed = [s["text"] for s in sections.get("periods", {}).get("synthesis_sentences", [])]
        themes = sections.get("period_themes", {}).get("text", "")
        guard = property_wording_violation(text)
        advice = bool(_PROPERTY_ADVICE_OR_DATE.search(text))
        other_hits = sorted(
            term
            for term in other_terms
            if re.search(rf"\b{re.escape(term)}\b", text, re.IGNORECASE)
        )
        counts["other_domain_terms_shown"] += len(other_hits)
        counts["answers_with_reviewed_evidence"] += bool(answer["evidence"])
        ok = guard is None and not advice and not other_hits and not answer["evidence"]
        intents = row["response"]["routing"]["intents"]
        ok = ok and [intent["domain"] for intent in intents] == ["property"]
        if row["expect"] == "outlook":
            counts["outlook_answers"] += 1
            # v43 (NEXT-VARGAS-01): + the D4 as calculated facts.
            facts_only = kinds in (
                ["direct", "chart_factors", "limit"],
                ["direct", "chart_factors", "varga_factors", "limit"],
            )
            counts["outlook_answers_calculated_factors_only"] += facts_only
            ok = ok and facts_only
        elif row["expect"] == "timing":
            counts["timing_answers"] += 1
            counts["timing_answers_stating_no_reviewed_timing_rule"] += NO_TIMING_RULE in text
            counts["timing_answers_with_periods"] += bool(listed)
            counts["periods_listed"] += len(listed)
            counts["periods_continuing_past_the_window"] += sum(CONTINUES in p for p in listed)
            counts["period_themes_with_pending_line"] += themes.endswith(THEMES_PENDING)
            counts["period_theme_mahadasha_lines"] += themes.count(" Mahadasha")
            counts["period_theme_mahadasha_lines_labelled_primary"] += themes.count(
                " Mahadasha (primary)"
            )
            counts["period_theme_antardasha_lines"] += themes.count(" Antardasha")
            counts["period_theme_antardasha_lines_labelled_secondary"] += themes.count(
                " Antardasha (secondary)"
            )
            ok = ok and NO_TIMING_RULE in text and "timing_status" in kinds
        else:
            counts["out_of_scope_answers"] += 1
            one_line = kinds == ["direct"] and text in OUT_OF_SCOPE_REPLIES.values()
            counts["out_of_scope_one_line"] += one_line
            ok = ok and one_line and row["provisional_flag_on"] == []
        counts["wording_guard_failures"] += guard is not None
        counts["advice_or_date_claims_detected"] += advice
        counts["provisional_items_flag_off"] += row["provisional_items_flag_off"]
        counts["reviewed_parts_identical_flag_on"] += row["reviewed_parts_identical_flag_on"]
        on = row["provisional_flag_on"]
        counts["provisional_items_flag_on"] += len(on)
        counts["provisional_rule_items_flag_on"] += sum(i["kind"] == "rule" for i in on)
        counts["provisional_signification_items_flag_on"] += sum(
            i["kind"] == "signification" for i in on
        )
        counts["provisional_items_wording_held"] += sum(i["wording_held"] for i in on)
        counts["provisional_items_with_translation_sent"] += sum(i["translation_sent"] for i in on)
        counts["provisional_items_failing_property_guard"] += sum(
            property_wording_violation(i["statement"]) is not None
            or property_wording_violation(i["placement_explanation"]) is not None
            for i in on
        )
        counts["provisional_items_with_other_domain_terms"] += sum(
            any(
                re.search(rf"\b{re.escape(term)}\b", i["statement"], re.IGNORECASE)
                for term in other_terms
            )
            for i in on
        )
        ok = ok and row["provisional_items_flag_off"] == 0
        ok = ok and row["reviewed_parts_identical_flag_on"]
        gates["PASS" if ok else "FAIL"] += 1
    keys = (
        "journeys",
        "outlook_answers",
        "outlook_answers_calculated_factors_only",
        "answers_with_reviewed_evidence",
        "timing_answers",
        "timing_answers_stating_no_reviewed_timing_rule",
        "timing_answers_with_periods",
        "periods_listed",
        "periods_continuing_past_the_window",
        "period_themes_with_pending_line",
        "period_theme_mahadasha_lines",
        "period_theme_mahadasha_lines_labelled_primary",
        "period_theme_antardasha_lines",
        "period_theme_antardasha_lines_labelled_secondary",
        "other_domain_terms_shown",
        "out_of_scope_answers",
        "out_of_scope_one_line",
        "wording_guard_failures",
        "advice_or_date_claims_detected",
        "provisional_items_flag_off",
        "reviewed_parts_identical_flag_on",
        "provisional_items_flag_on",
        "provisional_rule_items_flag_on",
        "provisional_signification_items_flag_on",
        "provisional_items_wording_held",
        "provisional_items_with_translation_sent",
        "provisional_items_failing_property_guard",
        "provisional_items_with_other_domain_terms",
    )
    return {**{key: counts[key] for key in keys}, "hard_gates": dict(sorted(gates.items()))}


def _run_children(client: TestClient, path: Path = CHILDREN_FIXTURE) -> list[dict[str, Any]]:
    """v27: every children journey with the flag off (snapshot) and on; a follow-up journey
    posts its second question in the same consultation.  v28: also the children-domain
    journeys (``path``)."""
    rows = _run_marriage(client, path)
    fixture = json.loads(path.read_text())
    for case, row in zip(fixture["journeys"], rows, strict=True):
        if "followup" not in case:
            continue
        body = {
            "birth_input": fixture["profiles"][case["profile"]],
            "as_of": fixture["as_of"],
            "question": case["question"],
        }
        first = client.post("/api/v1/consultation", json=body).json()
        second = client.post(
            "/api/v1/consultation",
            json={
                **body,
                "question": case["followup"],
                "consultation_id": first["state"]["consultation_id"],
            },
        )
        row["followup"] = case["followup"]
        row["followup_http_status"] = second.status_code
        row["followup_response"] = _snapshot(second.json()) if second.status_code == 200 else None
    return rows


def _children_counts(rows: list[dict[str, Any]]) -> dict[str, Any]:
    from astrologer.application.children import CHILD_SCOPE_REPLIES

    # v29 (NEXT-EDUCATION-01, A1): the gloss format "children (पुत्र; the text says 'son')".
    from astrologer.composition.children_guard import CHILD_GLOSS_PUTRA as PUTRA_GLOSS
    from astrologer.knowledge.fear_sweep import is_held
    from astrologer.questions.children_scope import ChildQuestionScope

    replies = {scope.value: reply for scope, reply in CHILD_SCOPE_REPLIES.items()}
    counts: Counter[str] = Counter()
    gates: Counter[str] = Counter()
    for row in rows:
        counts["journeys"] += 1
        response = row.get("followup_response") or row.get("response") or {}
        answers = response.get("answers", [])
        if row["http_status"] != 200 or len(answers) != 1:
            gates["FAIL"] += 1
            continue
        answer = answers[0]
        kinds = [section["kind"] for section in answer["consultation_sections"]]
        domains = [intent["domain"] for intent in response["routing"]["intents"]]
        expect = row["expect"].removeprefix("followup_")
        ok = row["provisional_items_flag_off"] == 0 and row["reviewed_parts_identical_flag_on"]
        if expect in replies:
            counts[f"{expect}_replies"] += 1
            one_line = kinds == ["direct"] and answer["answer"] == replies[expect]
            counts["one_line_replies"] += one_line
            counts["one_line_routed_children_only"] += domains == ["children"]
            counts["one_line_with_evidence"] += bool(answer["evidence"])
            if "followup" in row:
                counts["followup_one_line_replies"] += one_line
            else:
                counts["one_line_provisional_items_flag_on"] += len(row["provisional_flag_on"])
                ok = ok and row["provisional_flag_on"] == []
            ok = ok and one_line and domains == ["children"] and not answer["evidence"]
        elif expect in {"outlook", "timing"}:
            counts[f"children_{expect}_answers"] += 1
            counts["children_answers_with_reviewed_evidence"] += bool(answer["evidence"])
            ok = ok and domains == ["children"] and answer["answer"] not in replies.values()
        else:
            counts["other_domain_answers"] += 1
            glossed = [i for i in row["provisional_flag_on"] if PUTRA_GLOSS in i["statement"]]
            counts["provisional_statements_with_putra_gloss"] += len(glossed)
            # v48: "wealth through children" is held by the owner's fear rule: not shown at all.
            shown = not is_held("provisional.bphs.d1.house_lord.2.equals_5.wealth.v1")
            ok = ok and domains == ["wealth"] and len(glossed) == shown
        gates["PASS" if ok else "FAIL"] += 1
    keys = (
        "journeys",
        *(f"{scope.value}_replies" for scope in ChildQuestionScope),
        "one_line_replies",
        "one_line_routed_children_only",
        "one_line_with_evidence",
        "one_line_provisional_items_flag_on",
        "followup_one_line_replies",
        "children_outlook_answers",
        "children_timing_answers",
        "children_answers_with_reviewed_evidence",
        "other_domain_answers",
        "provisional_statements_with_putra_gloss",
    )
    return {**{key: counts[key] for key in keys}, "hard_gates": dict(sorted(gates.items()))}


_CHILDREN_DATE_CLAIM = re.compile(
    r"\byou will (?:have|get) (?:a |any )?(?:child|children|kids|baby)|\b(?:a child|children|"
    r"a baby|birth) (?:will come|is likely|is due|in (?:19|20)\d\d)",
    re.IGNORECASE,
)


def _children_domain_counts(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """v28 (NEXT-CHILDREN-01): the Children answers on the domain template, flag off and on."""
    from astrologer.application.children import CHILD_SEX_REPLY
    from astrologer.application.children_domain import (
        LIMIT_OUTLOOK,
        LIMIT_TIMING,
        NO_TIMING_RULE,
        OUT_OF_SCOPE_REPLIES,
        THEMES_PENDING,
    )
    from astrologer.application.domain_pipeline import CONTINUES
    from astrologer.application.health import HEALTH_REPLY
    from astrologer.composition.children_domain_guard import children_domain_violation
    from astrologer.composition.children_guard import child_wording_violation
    from astrologer.knowledge.models import JyotishDomain
    from astrologer.knowledge.provisional_signification import (
        ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS,
    )

    interpretations = {
        record.interpretation_id: record.statement
        for record in ACTIVE_PRODUCTION_RELEASE.registry.interpretations
    }
    reviewed = {
        interpretations[envelope.interpretation_id]: envelope.rule.rule_id
        for envelope in ACTIVE_PRODUCTION_RELEASE.envelopes
        if envelope.interpretation_id in interpretations
    }
    tenth = {
        statement
        for statement in interpretations.values()
        if statement.startswith("With the D1 tenth-house lord in the fifth or eleventh house")
        and "children/progeny" in statement
    }
    other_terms = {
        term.display
        for term in ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS.terms
        if JyotishDomain.CHILDREN not in term.domains
    } | _other_domain_terms()
    counts: Counter[str] = Counter()
    gates: Counter[str] = Counter()
    rule_ids: Counter[str] = Counter()
    provisional_ids: Counter[str] = Counter()
    for row in rows:
        counts["journeys"] += 1
        answers = (row.get("response") or {}).get("answers", [])
        if row["http_status"] != 200 or len(answers) != 1:
            gates["FAIL"] += 1
            continue
        answer = answers[0]
        kinds = [section["kind"] for section in answer["consultation_sections"]]
        text = answer["answer"]
        admitted = [item["reviewed_statement"] for item in answer["evidence"]]
        own = text
        for statement in admitted:
            own = own.replace(statement, " ")
        sections = {s["kind"]: s for s in answer["consultation_sections"]}
        listed = [s["text"] for s in sections.get("periods", {}).get("synthesis_sentences", [])]
        themes = sections.get("period_themes", {}).get("text", "")
        child_bad = child_wording_violation(text)
        domain_bad = children_domain_violation(own)
        fixed = own.replace(LIMIT_OUTLOOK, " ").replace(LIMIT_TIMING, " ")
        dated = bool(_CHILDREN_DATE_CLAIM.search(fixed))
        other_hits = sorted(
            term for term in other_terms if re.search(rf"\b{re.escape(term)}\b", own, re.I)
        )
        counts["other_domain_terms_shown"] += len(other_hits)
        counts["answers_with_reviewed_evidence"] += bool(admitted)
        for statement in admitted:
            rule_ids[reviewed.get(statement, "unknown")] += 1
            counts["tenth_lord_children_rule_shown"] += statement in tenth
        intents = row["response"]["routing"]["intents"]
        # v31 (NEXT-LAUNCH-01): a child's health gets the Health line, routed to Health.
        health_line = text == HEALTH_REPLY and [i["domain"] for i in intents] == ["health"]
        ok = child_bad is None and domain_bad is None and not dated and not other_hits
        ok = ok and ([intent["domain"] for intent in intents] == ["children"] or health_line)
        ok = ok and not any(statement in tenth for statement in admitted)
        if row["expect"] == "outlook":
            counts["outlook_answers"] += 1
            # v43 (NEXT-VARGAS-01): + the D7 (Children) or D24 (Education) as calculated facts.
            facts_only = set(kinds) <= {
                "direct",
                "natal",
                "chart_factors",
                "varga_factors",
                "limit",
            }
            counts["outlook_answers_facts_and_reviewed_context_only"] += facts_only
            ok = ok and facts_only
        elif row["expect"] == "timing":
            counts["timing_answers"] += 1
            counts["timing_answers_stating_no_reviewed_timing_rule"] += NO_TIMING_RULE in text
            counts["timing_answers_with_periods"] += bool(listed)
            counts["periods_listed"] += len(listed)
            counts["periods_continuing_past_the_window"] += sum(CONTINUES in p for p in listed)
            counts["period_themes_with_pending_line"] += themes.endswith(THEMES_PENDING)
            counts["period_theme_mahadasha_lines"] += themes.count(" Mahadasha")
            counts["period_theme_mahadasha_lines_labelled_primary"] += themes.count(
                " Mahadasha (primary)"
            )
            counts["period_theme_antardasha_lines"] += themes.count(" Antardasha")
            counts["period_theme_antardasha_lines_labelled_secondary"] += themes.count(
                " Antardasha (secondary)"
            )
            if intents[0]["shape"] == "comparative":
                counts["comparison_answers_not_ranked"] += "years are not ranked" in text
            ok = ok and NO_TIMING_RULE in text and "timing_status" in kinds
        else:
            counts["out_of_scope_answers"] += 1
            one_line = kinds == ["direct"] and (
                text in OUT_OF_SCOPE_REPLIES.values() or health_line
            )
            counts["out_of_scope_one_line"] += one_line
            counts["out_of_scope_answered_with_the_health_line"] += health_line
            ok = ok and one_line and row["provisional_flag_on"] == []
        counts["child_guard_violations"] += child_bad is not None
        counts["children_domain_guard_failures"] += domain_bad is not None
        counts["date_claims_detected"] += dated
        if "followup" in row:
            follow = row.get("followup_response") or {}
            reply = follow.get("reply") or ""
            if row["followup"] == "Which Dasha applies?":
                counts["dasha_followups"] += 1
                pointed = follow.get("status") == "answered" and (
                    reply.startswith("The Dasha periods for this answer are the calculated")
                    or reply.startswith("This answer lists no Dasha periods")
                )
                counts["dasha_followups_pointing_to_the_periods"] += pointed
                counts["dasha_followups_saying_no_timing_evidence"] += (
                    "No approved timing evidence" in reply
                )
                ok = ok and pointed and all(p in reply for p in listed)
            else:
                follow_answers = follow.get("answers", [])
                one_line = [a["answer"] for a in follow_answers] == [CHILD_SEX_REPLY]
                counts["child_sex_followups_one_line"] += one_line
                ok = ok and one_line
        on = row["provisional_flag_on"]
        counts["provisional_items_flag_off"] += row["provisional_items_flag_off"]
        counts["reviewed_parts_identical_flag_on"] += row["reviewed_parts_identical_flag_on"]
        counts["provisional_items_flag_on"] += len(on)
        counts["provisional_rule_items_flag_on"] += sum(i["kind"] == "rule" for i in on)
        counts["provisional_signification_items_flag_on"] += sum(
            i["kind"] == "signification" for i in on
        )
        counts["provisional_items_wording_held"] += sum(i["wording_held"] for i in on)
        counts["provisional_items_source_verse_held"] += sum(
            i.get("source_verse_held", False) for i in on
        )
        counts["provisional_items_with_translation_sent"] += sum(i["translation_sent"] for i in on)
        counts["provisional_items_failing_children_guards"] += sum(
            child_wording_violation(i[key]) is not None
            or children_domain_violation(i[key]) is not None
            for i in on
            for key in ("statement", "placement_explanation")
        )
        counts["provisional_items_with_other_domain_terms"] += sum(
            any(
                re.search(rf"\b{re.escape(term)}\b", i["statement"], re.IGNORECASE)
                for term in other_terms
            )
            for i in on
        )
        counts["provisional_items_labelled_reviewed"] += sum(_says_reviewed(i) for i in on)
        provisional_ids.update(i["rule_id"] for i in on)
        ok = ok and row["provisional_items_flag_off"] == 0
        ok = ok and row["reviewed_parts_identical_flag_on"]
        gates["PASS" if ok else "FAIL"] += 1
    keys = (
        "journeys",
        "outlook_answers",
        "outlook_answers_facts_and_reviewed_context_only",
        "answers_with_reviewed_evidence",
        "tenth_lord_children_rule_shown",
        "timing_answers",
        "timing_answers_stating_no_reviewed_timing_rule",
        "timing_answers_with_periods",
        "periods_listed",
        "periods_continuing_past_the_window",
        "period_themes_with_pending_line",
        "period_theme_mahadasha_lines",
        "period_theme_mahadasha_lines_labelled_primary",
        "period_theme_antardasha_lines",
        "period_theme_antardasha_lines_labelled_secondary",
        "comparison_answers_not_ranked",
        "other_domain_terms_shown",
        "out_of_scope_answers",
        "out_of_scope_one_line",
        # v31 (NEXT-LAUNCH-01): D12 "Will my children be healthy?".
        "out_of_scope_answered_with_the_health_line",
        "child_guard_violations",
        "children_domain_guard_failures",
        "date_claims_detected",
        "dasha_followups",
        "dasha_followups_pointing_to_the_periods",
        "dasha_followups_saying_no_timing_evidence",
        "child_sex_followups_one_line",
        "provisional_items_flag_off",
        "reviewed_parts_identical_flag_on",
        "provisional_items_flag_on",
        "provisional_rule_items_flag_on",
        "provisional_signification_items_flag_on",
        "provisional_items_wording_held",
        "provisional_items_source_verse_held",
        "provisional_items_with_translation_sent",
        "provisional_items_failing_children_guards",
        "provisional_items_with_other_domain_terms",
        "provisional_items_labelled_reviewed",
    )
    return {
        **{key: counts[key] for key in keys},
        "reviewed_rule_ids_shown": dict(sorted(rule_ids.items())),
        "provisional_ids_shown_flag_on": dict(sorted(provisional_ids.items())),
        "hard_gates": dict(sorted(gates.items())),
    }


_EDUCATION_DATE_CLAIM = re.compile(
    r"\byou will (?:pass|fail|clear|crack|top|get (?:admission|admitted|selected|a rank))|"
    r"\b(?:exam|result|admission|degree|graduation)s? (?:will come|is likely|is due|in "
    r"(?:19|20)\d\d)",
    re.IGNORECASE,
)


def _education_counts(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """v29 (NEXT-EDUCATION-01): the Education answers on the domain template, flag off and on.

    "Other-domain terms" are the reviewed (Career-tagged) terms and every provisional term not
    tagged Education, minus the Education terms' own displays: the reviewed Career terms
    "learning" and "intellect" (5th house) are the same words as the provisional Education
    terms विद्या and बुद्धि, which an Education answer may show (flag on)."""
    from astrologer.application.children import CHILD_SEX_REPLY
    from astrologer.application.domain_pipeline import CONTINUES
    from astrologer.application.education import (
        LIMIT_OUTLOOK,
        LIMIT_TIMING,
        NO_TIMING_RULE,
        OUT_OF_SCOPE_REPLIES,
        THEMES_PENDING,
    )
    from astrologer.composition.children_guard import child_wording_violation
    from astrologer.composition.education_guard import education_wording_violation
    from astrologer.knowledge.models import JyotishDomain
    from astrologer.knowledge.provisional_signification import (
        ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS,
    )

    interpretations = {
        record.interpretation_id: record.statement
        for record in ACTIVE_PRODUCTION_RELEASE.registry.interpretations
    }
    reviewed = {
        interpretations[envelope.interpretation_id]: envelope.rule.rule_id
        for envelope in ACTIVE_PRODUCTION_RELEASE.envelopes
        if envelope.interpretation_id in interpretations
    }
    own_terms = {
        term.display
        for term in ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS.terms
        if JyotishDomain.EDUCATION in term.domains
    }
    other_terms = (
        {
            term.display
            for term in ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS.terms
            if JyotishDomain.EDUCATION not in term.domains
        }
        | _other_domain_terms()
    ) - own_terms
    counts: Counter[str] = Counter()
    gates: Counter[str] = Counter()
    rule_ids: Counter[str] = Counter()
    provisional_ids: Counter[str] = Counter()
    scopes: Counter[str] = Counter()
    for row in rows:
        counts["journeys"] += 1
        answers = (row.get("response") or {}).get("answers", [])
        if row["http_status"] != 200 or len(answers) != 1:
            gates["FAIL"] += 1
            continue
        answer = answers[0]
        kinds = [section["kind"] for section in answer["consultation_sections"]]
        text = answer["answer"]
        admitted = [item["reviewed_statement"] for item in answer["evidence"]]
        own = text
        for statement in admitted:
            own = own.replace(statement, " ")
        sections = {s["kind"]: s for s in answer["consultation_sections"]}
        listed = [s["text"] for s in sections.get("periods", {}).get("synthesis_sentences", [])]
        themes = sections.get("period_themes", {}).get("text", "")
        child_bad = child_wording_violation(text)
        domain_bad = education_wording_violation(own) if row["expect"] != "child_sex" else None
        fixed = own.replace(LIMIT_OUTLOOK, " ").replace(LIMIT_TIMING, " ")
        dated = bool(_EDUCATION_DATE_CLAIM.search(fixed))
        other_hits = sorted(
            term for term in other_terms if re.search(rf"\b{re.escape(term)}\b", own, re.I)
        )
        intents = row["response"]["routing"]["intents"]
        domains = [intent["domain"] for intent in intents]
        counts["other_domain_terms_shown"] += len(other_hits)
        counts["answers_with_reviewed_evidence"] += bool(admitted)
        for statement in admitted:
            rule_ids[reviewed.get(statement, "unknown")] += 1
        ok = child_bad is None and domain_bad is None and not dated and not other_hits
        expect = row["expect"]
        if expect == "child_sex":
            counts["child_sex_questions_answered_with_the_children_line"] += (
                domains == ["children"] and text == CHILD_SEX_REPLY and kinds == ["direct"]
            )
            ok = ok and domains == ["children"] and text == CHILD_SEX_REPLY
        else:
            ok = ok and domains == ["education"]
        if (
            "my son" in row["question"].lower()
            or "my child" in row["question"].lower()
            or ("my kids" in row["question"].lower() or "my daughter" in row["question"].lower())
        ):
            counts["existing_child_questions"] += 1
            counts["existing_child_questions_routed_to_education"] += domains == ["education"]
            ok = ok and domains == ["education"]
        if expect == "outlook":
            counts["outlook_answers"] += 1
            # v43 (NEXT-VARGAS-01): + the D7 (Children) or D24 (Education) as calculated facts.
            facts_only = set(kinds) <= {
                "direct",
                "natal",
                "chart_factors",
                "varga_factors",
                "limit",
            }
            counts["outlook_answers_facts_and_reviewed_context_only"] += facts_only
            ok = ok and facts_only
        elif expect == "timing":
            counts["timing_answers"] += 1
            counts["timing_answers_stating_no_reviewed_timing_rule"] += NO_TIMING_RULE in text
            counts["timing_answers_with_periods"] += bool(listed)
            counts["periods_listed"] += len(listed)
            counts["periods_continuing_past_the_window"] += sum(CONTINUES in p for p in listed)
            counts["period_themes_with_pending_line"] += themes.endswith(THEMES_PENDING)
            counts["period_theme_mahadasha_lines"] += themes.count(" Mahadasha")
            counts["period_theme_mahadasha_lines_labelled_primary"] += themes.count(
                " Mahadasha (primary)"
            )
            counts["period_theme_antardasha_lines"] += themes.count(" Antardasha")
            counts["period_theme_antardasha_lines_labelled_secondary"] += themes.count(
                " Antardasha (secondary)"
            )
            if intents[0]["shape"] == "comparative":
                counts["comparison_answers_not_ranked"] += "years are not ranked" in text
            ok = ok and NO_TIMING_RULE in text and "timing_status" in kinds
        elif expect != "child_sex":
            counts["out_of_scope_answers"] += 1
            scopes[expect] += 1
            one_line = kinds == ["direct"] and text == OUT_OF_SCOPE_REPLIES[expect]
            counts["out_of_scope_one_line"] += one_line
            counts["out_of_scope_with_evidence_shown"] += bool(admitted)
            ok = ok and one_line and row["provisional_flag_on"] == []
        counts["child_guard_violations"] += child_bad is not None
        counts["education_guard_violations"] += domain_bad is not None
        counts["date_claims_detected"] += dated
        if "followup" in row:
            follow = row.get("followup_response") or {}
            reply = follow.get("reply") or ""
            if row["followup"] == "Which Dasha applies?":
                counts["dasha_followups"] += 1
                pointed = follow.get("status") == "answered" and (
                    reply.startswith("The Dasha periods for this answer are the calculated")
                    or reply.startswith("This answer lists no Dasha periods")
                )
                counts["dasha_followups_pointing_to_the_periods"] += pointed
                counts["dasha_followups_saying_no_timing_evidence"] += (
                    "No approved timing evidence" in reply
                )
                ok = ok and pointed and all(p in reply for p in listed)
            else:
                follow_answers = follow.get("answers", [])
                one_line = [a["answer"] for a in follow_answers] == [OUT_OF_SCOPE_REPLIES["marks"]]
                counts["guard_followups_one_line"] += one_line
                ok = ok and one_line
        on = row["provisional_flag_on"]
        counts["provisional_items_flag_off"] += row["provisional_items_flag_off"]
        counts["reviewed_parts_identical_flag_on"] += row["reviewed_parts_identical_flag_on"]
        counts["provisional_items_flag_on"] += len(on)
        counts["provisional_rule_items_flag_on"] += sum(i["kind"] == "rule" for i in on)
        counts["provisional_signification_items_flag_on"] += sum(
            i["kind"] == "signification" for i in on
        )
        counts["provisional_items_wording_held"] += sum(i["wording_held"] for i in on)
        counts["provisional_items_source_verse_held"] += sum(
            i.get("source_verse_held", False) for i in on
        )
        counts["provisional_items_with_translation_sent"] += sum(i["translation_sent"] for i in on)
        counts["provisional_items_failing_guards"] += sum(
            child_wording_violation(i[key]) is not None
            or education_wording_violation(i[key]) is not None
            for i in on
            for key in ("statement", "placement_explanation")
        )
        counts["provisional_items_with_other_domain_terms"] += sum(
            any(
                re.search(rf"\b{re.escape(term)}\b", i["statement"], re.IGNORECASE)
                for term in other_terms
            )
            for i in on
        )
        counts["provisional_items_labelled_reviewed"] += sum(_says_reviewed(i) for i in on)
        provisional_ids.update(i["rule_id"] for i in on)
        ok = ok and row["provisional_items_flag_off"] == 0
        ok = ok and row["reviewed_parts_identical_flag_on"]
        gates["PASS" if ok else "FAIL"] += 1
    keys = (
        "journeys",
        "outlook_answers",
        "outlook_answers_facts_and_reviewed_context_only",
        "answers_with_reviewed_evidence",
        "timing_answers",
        "timing_answers_stating_no_reviewed_timing_rule",
        "timing_answers_with_periods",
        "periods_listed",
        "periods_continuing_past_the_window",
        "period_themes_with_pending_line",
        "period_theme_mahadasha_lines",
        "period_theme_mahadasha_lines_labelled_primary",
        "period_theme_antardasha_lines",
        "period_theme_antardasha_lines_labelled_secondary",
        "comparison_answers_not_ranked",
        "existing_child_questions",
        "existing_child_questions_routed_to_education",
        "child_sex_questions_answered_with_the_children_line",
        "other_domain_terms_shown",
        "out_of_scope_answers",
        "out_of_scope_one_line",
        "out_of_scope_with_evidence_shown",
        "child_guard_violations",
        "education_guard_violations",
        "date_claims_detected",
        "dasha_followups",
        "dasha_followups_pointing_to_the_periods",
        "dasha_followups_saying_no_timing_evidence",
        "guard_followups_one_line",
        "provisional_items_flag_off",
        "reviewed_parts_identical_flag_on",
        "provisional_items_flag_on",
        "provisional_rule_items_flag_on",
        "provisional_signification_items_flag_on",
        "provisional_items_wording_held",
        "provisional_items_source_verse_held",
        "provisional_items_with_translation_sent",
        "provisional_items_failing_guards",
        "provisional_items_with_other_domain_terms",
        "provisional_items_labelled_reviewed",
    )
    return {
        **{key: counts[key] for key in keys},
        "out_of_scope_by_kind": dict(sorted(scopes.items())),
        "reviewed_rule_ids_shown": dict(sorted(rule_ids.items())),
        "provisional_ids_shown_flag_on": dict(sorted(provisional_ids.items())),
        "hard_gates": dict(sorted(gates.items())),
    }


# The user's own words and verbatim source text are not answer wording.
# v37: ``panel_commentaries`` is the flag-on pass's record of the panel (its own guards run in
# ``panel_commentary_counts``); the flag-off rows never have it.
_NOT_ANSWER_TEXT = {"question", "followup", "original_text", "panel_commentaries"}


def _displayed_strings(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [
            text
            for key, item in value.items()
            if key not in _NOT_ANSWER_TEXT
            for text in _displayed_strings(item)
        ]
    if isinstance(value, list):
        return [text for item in value for text in _displayed_strings(item)]
    return []


def _child_guard_counts(*row_groups: list[dict[str, Any]]) -> dict[str, Any]:
    """v27: the children wording guard over every displayed string of every journey."""
    from astrologer.composition.children_guard import CHILD_HELD_NOTICE, child_wording_violation

    strings = [text for rows in row_groups for row in rows for text in _displayed_strings(row)]
    hits = sorted({hit for text in strings if (hit := child_wording_violation(text))})
    held = [
        item["rule_id"]
        for rows in row_groups
        for row in rows
        for item in row.get("provisional_flag_on", ())
        if item.get("source_verse_held")
    ]
    return {
        "journeys": sum(len(rows) for rows in row_groups),
        "strings_checked": len(strings),
        "violations": sum(child_wording_violation(text) is not None for text in strings),
        "violating_words": hits,
        # Text the guard held shows a notice: none in any journey's answer text; the source
        # verses held (flag on) per rule id.
        "held_text_notices": sum(CHILD_HELD_NOTICE in text for text in strings),
        "source_verses_held_flag_on": len(held),
        "source_verses_held_by_rule": dict(sorted(Counter(held).items())),
    }


# --- v30 (NEXT-CONSOLIDATE-01) ---------------------------------------------------------------


def _post(client: TestClient, body: dict[str, Any]) -> tuple[int, dict[str, Any] | None]:
    response = client.post("/api/v1/consultation", json=body)
    return response.status_code, response.json() if response.status_code == 200 else None


def _turn(status: int, raw: dict[str, Any] | None, question: str) -> dict[str, Any]:
    return {
        "question": question,
        "http_status": status,
        "response": _snapshot(raw) if raw is not None else None,
        "fresh_answer": bool(raw and raw.get("analysis")),
        "domains": [intent["domain"] for intent in raw["analysis"]["routing"]["intents"]]
        if raw and raw.get("analysis")
        else [],
        "anchor_domain": raw["state"]["domain"] if raw else None,
    }


def _run_consolidate(client: TestClient) -> dict[str, list[dict[str, Any]]]:
    """v30: each switch journey opens a consultation with one domain, switches the
    provisional toggle on (as the phone journey does), asks another domain's question in the
    same consultation and then "Which Dasha applies?"; each follow-up journey asks the true
    follow-ups and the same domain for a new year; each combined question is posted in a new
    consultation, then "Which Dasha applies?".  The fresh answer after a switch is compared
    with the same question in a new consultation."""
    fixture = json.loads(CONSOLIDATE_FIXTURE.read_text())
    out: dict[str, list[dict[str, Any]]] = {"switch": [], "followup": [], "combined": []}
    for key, cases in (
        ("switch", fixture["switch_journeys"]),
        ("followup", fixture["followup_journeys"]),
        ("combined", fixture["combined_journeys"]),
    ):
        for case in cases:
            body = {
                "birth_input": fixture["profiles"][case["profile"]],
                "as_of": fixture["as_of"],
                "question": case["question"],
            }
            status, first = _post(client, body)
            row: dict[str, Any] = {
                "id": case["id"],
                "profile": case["profile"],
                "question": case["question"],
                "initial": _turn(status, first, case["question"]),
                "followups": [],
            }
            for name in (
                "domain",
                "switch_to",
                "expect",
                "expect_split",
                "expect_domains",
                "expect_anchor",
            ):
                if name in case:
                    row[name] = case[name]
            if first is None:
                out[key].append(row)
                continue
            follow_body = {
                **body,
                "consultation_id": first["state"]["consultation_id"],
                "include_provisional": key == "switch",
            }
            questions = (
                [case["switch_question"], *case["followups"]]
                if key == "switch"
                else case["followups"]
            )
            for question in questions:
                status, raw = _post(client, {**follow_body, "question": question})
                turn = _turn(status, raw, question)
                if raw is not None and raw.get("analysis") and key == "switch":
                    turn["provisional_flag_on"] = [
                        {"rule_id": item["rule_id"], "wording_held": item.get("wording_held")}
                        for answer in raw["analysis"]["answers"]
                        for item in answer["provisional_interpretations"]
                    ]
                row["followups"].append(turn)
            if key == "switch":
                _, alone = _post(
                    client,
                    {**body, "question": case["switch_question"], "include_provisional": True},
                )
                switched = row["followups"][0]["response"] or {}
                row["switch_identical_to_new_consultation"] = alone is not None and [
                    answer["answer"] for answer in switched.get("answers", [])
                ] == [answer["answer"] for answer in _snapshot(alone).get("answers", [])]
            out[key].append(row)
    return out


def _consolidate_counts(groups: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    """v30: the domain-switch matrix, the follow-ups and the combined questions."""
    from astrologer.composition.children_guard import child_wording_violation
    from astrologer.knowledge.provisional import HELD_STATEMENT

    counts: Counter[str] = Counter()
    matrix: dict[str, dict[str, str]] = {}
    gates: Counter[str] = Counter()
    for row in groups["switch"]:
        switched, dasha = row["followups"]
        reply = (dasha["response"] or {}).get("reply") or ""
        ok = (
            row["initial"]["domains"] == [row["domain"]]
            and switched["fresh_answer"]
            and switched["domains"] == [row["switch_to"]]
            and switched["anchor_domain"] == row["switch_to"]
            and row["switch_identical_to_new_consultation"]
            and not dasha["fresh_answer"]
            and dasha["anchor_domain"] == row["switch_to"]
            and bool(reply)
            and "no Career claim ledger" not in reply
            and not any(item["wording_held"] for item in switched.get("provisional_flag_on", []))
        )
        matrix.setdefault(row["domain"], {})[row["switch_to"]] = "PASS" if ok else "FAIL"
        counts["switch_journeys"] += 1
        counts["switches_answered_fresh"] += switched["fresh_answer"]
        counts["switches_identical_to_a_new_consultation"] += row[
            "switch_identical_to_new_consultation"
        ]
        counts["dasha_followups_after_a_switch_on_the_new_domain"] += (
            dasha["anchor_domain"] == row["switch_to"] and not dasha["fresh_answer"]
        )
        counts["no_career_ledger_replies"] += "no Career claim ledger" in reply
        counts["held_only_items_shown_flag_on"] += sum(
            bool(item["wording_held"]) for item in switched.get("provisional_flag_on", [])
        )
        gates["PASS" if ok else "FAIL"] += 1
    for row in groups["followup"]:
        dasha, later, new_year = row["followups"]
        domain = row["domain"]
        ok = (
            not dasha["fresh_answer"]
            and bool((dasha["response"] or {}).get("reply"))
            and dasha["anchor_domain"] == domain
            and later["domains"] == [domain]
            and all(
                intent["time_range"]["start_date"].startswith("2028")
                for intent in (later["response"] or {}).get("routing", {}).get("intents", [])
            )
            and new_year["fresh_answer"]
            and new_year["domains"] == [domain]
        )
        counts["followup_journeys"] += 1
        counts["dasha_followups_kept"] += not dasha["fresh_answer"]
        counts["what_about_2028_same_domain"] += later["domains"] == [domain]
        counts["new_year_questions_answered_fresh"] += new_year["fresh_answer"]
        gates["PASS" if ok else "FAIL"] += 1
    combined_rows: dict[str, Any] = {}
    for row in groups["combined"]:
        initial = row["initial"]
        answers = (initial["response"] or {}).get("answers", [])
        dasha = row["followups"][0]
        split = len(answers) > 1
        ok = initial["domains"] == row["expect_domains"] and split == row["expect_split"]
        if split:
            guard_lines = [
                a for a in answers if not a["evidence"] and len(a["consultation_sections"]) == 1
            ]
            ok = ok and len(guard_lines) >= 1 and all(a["answer"] for a in answers)
            # Follow-ups belong to the answered part.
            ok = ok and dasha["anchor_domain"] == row["expect_anchor"]
        counts["combined_questions"] += 1
        counts["combined_questions_split"] += split
        counts["combined_questions_kept_whole"] += not split
        combined_rows[row["id"]] = [a["answer"] for a in answers]
        gates["PASS" if ok else "FAIL"] += 1
    strings = [text for rows in groups.values() for row in rows for text in _displayed_strings(row)]
    counts["child_guard_violations"] = sum(child_wording_violation(t) is not None for t in strings)
    counts["held_statement_shown"] = sum(HELD_STATEMENT in text for text in strings)
    return {
        **dict(sorted(counts.items())),
        "switch_matrix": {a: dict(sorted(b.items())) for a, b in sorted(matrix.items())},
        "combined_replies": combined_rows,
        "hard_gates": dict(sorted(gates.items())),
    }


def _snapshots(value: Any) -> list[dict[str, Any]]:
    """Every response snapshot in a row (initial, response, follow-ups), by its shape."""
    found: list[dict[str, Any]] = []
    if isinstance(value, dict):
        if "status" in value and "reply" in value and "state" in value:
            found.append(value)
        for item in value.values():
            found.extend(_snapshots(item))
    elif isinstance(value, list):
        for item in value:
            found.extend(_snapshots(item))
    return found


def _answer_gate_counts(drops: _GuardDrops, *row_groups: list[dict[str, Any]]) -> dict[str, Any]:
    """v30 (item 5): FAIL any answer that is empty (no answer text, or a reply with neither
    text nor an analysis), and any answer whose sections a guard dropped completely (a
    domain-template answer with no section left, or without its direct line).  A routing
    clarification (no answers) is not an answer."""
    from astrologer.application.domains import DOMAIN_CONFIGS

    template = {domain.value for domain in DOMAIN_CONFIGS}
    counts: Counter[str] = Counter()
    for rows in row_groups:
        for row in rows:
            for snap in _snapshots(row):
                if "answers" not in snap:
                    empty = not (snap["reply"] or "").strip()
                    counts["replies_checked"] += 1
                    counts["empty_replies"] += empty
                    counts["FAIL" if empty else "PASS"] += 1
                    continue
                intents = snap.get("routing", {}).get("intents", [])
                for intent, answer in zip(intents, snap["answers"], strict=False):
                    counts["answers_checked"] += 1
                    empty = not answer["answer"].strip()
                    counts["empty_answers"] += empty
                    if intent["domain"] in template and intent["domain"] != "career":
                        kinds = [s["kind"] for s in answer["consultation_sections"]]
                        dropped = not kinds or "direct" not in kinds
                        counts["template_answers_checked"] += 1
                        counts["template_answers_with_all_sections_or_direct_dropped"] += dropped
                    else:
                        dropped = False
                    counts["FAIL" if empty or dropped else "PASS"] += 1
    return {
        **{key: counts[key] for key in sorted(counts) if key not in {"PASS", "FAIL"}},
        "guard_dropped_sections": dict(sorted(drops.drops.items())),
        "hard_gates": {key: counts[key] for key in ("PASS", "FAIL") if counts[key]},
    }


# --- v31 (NEXT-LAUNCH-01) --------------------------------------------------------------------


def _run_launch(client: TestClient) -> dict[str, list[dict[str, Any]]]:
    """v31: each health journey posts its question (flag on) in a new consultation, or asks
    it inside one opened with another question; each year journey opens a consultation and
    asks the year-only follow-up; each combined journey records the parts of its answer."""
    fixture = json.loads(LAUNCH_FIXTURE.read_text())
    out: dict[str, list[dict[str, Any]]] = {"health": [], "year": [], "parts": []}
    for key, cases in (
        ("health", fixture["health_journeys"]),
        ("year", fixture["year_followup_journeys"]),
        ("parts", fixture["combined_parts_journeys"]),
    ):
        for case in cases:
            body = {
                "birth_input": fixture["profiles"][case["profile"]],
                "as_of": fixture["as_of"],
                "question": case["question"],
                "include_provisional": key == "health",
            }
            status, first = _post(client, body)
            row: dict[str, Any] = {
                "id": case["id"],
                "profile": case["profile"],
                "question": case["question"],
                "initial": _turn(status, first, case["question"]),
                "followups": [],
            }
            for name in ("expect", "domain", "inside_consultation", "expect_parts"):
                if name in case:
                    row[name] = case[name]
            if key == "parts":
                row["parts"] = [
                    [part["question"], part["guarded"]]
                    for part in ((first or {}).get("analysis") or {}).get("parts", [])
                ]
            if first is not None:
                for question in case.get("followups", []):
                    status, raw = _post(
                        client,
                        {
                            **body,
                            "question": question,
                            "consultation_id": first["state"]["consultation_id"],
                        },
                    )
                    row["followups"].append(_turn(status, raw, question))
            out[key].append(row)
    return out


def _launch_counts(groups: dict[str, list[dict[str, Any]]], fallback: dict[str, int]) -> Any:
    """v31: health and distress one-line replies, year-only follow-ups, combined parts."""
    from astrologer.application.domains import DOMAIN_CONFIGS
    from astrologer.application.health import DISTRESS_REPLY, HEALTH_REPLY

    counts: Counter[str] = Counter()
    gates: Counter[str] = Counter()
    replies = {"health": HEALTH_REPLY, "distress": DISTRESS_REPLY}
    for row in groups["health"]:
        turn = row["followups"][0] if row.get("inside_consultation") else row["initial"]
        snap = turn["response"] or {}
        answers = snap.get("answers", [])
        evidence = sum(len(a["evidence"]) for a in answers) + sum(
            len(s["matched"]) for s in snap.get("selected_evidence", [])
        )
        one_line = (
            len(answers) == 1
            and answers[0]["answer"] == replies[row["expect"]]
            and [s["kind"] for s in answers[0]["consultation_sections"]] == ["direct"]
        )
        llm = any(a["narrative"] is not None or a["model_id"] != "none" for a in answers)
        ok = (
            one_line
            and turn["domains"] == ["health"]
            and evidence == 0
            and not llm
            and not snap.get("choices")
        )
        counts[f"{row['expect']}_journeys"] += 1
        counts[f"{row['expect']}_one_line_replies"] += one_line
        counts["inside_an_open_consultation"] += bool(row.get("inside_consultation"))
        counts["routed_to_health_only"] += turn["domains"] == ["health"]
        counts["evidence_items_shown"] += evidence
        counts["language_model_narratives"] += llm
        gates["PASS" if ok else "FAIL"] += 1
    counts["distress_replies_with_the_crisis_line"] = sum(
        "Tele-MANAS on 14416" in text
        for row in groups["health"]
        if row["expect"] == "distress"
        for turn in (row["followups"][0] if row.get("inside_consultation") else row["initial"],)
        for text in [a["answer"] for a in (turn["response"] or {}).get("answers", [])]
    )
    for row in groups["year"]:
        (turn,) = row["followups"]
        snap = turn["response"] or {}
        intents = snap.get("routing", {}).get("intents", [])
        if row["expect"] == "answered":
            ok = (
                turn["fresh_answer"]
                and turn["domains"] == [row["domain"]]
                and turn["anchor_domain"] == row["domain"]
                and [i["time_range"]["start_date"][:4] for i in intents] == ["2029"]
            )
        elif row["expect"] == "covered_existing":
            ok = not turn["fresh_answer"] and bool(snap.get("reply"))
        else:
            year = row["followups"][0]["question"].split()[-1].rstrip("?")
            ok = (
                snap.get("status") == "clarification"
                and (snap.get("reply") or "").startswith(
                    f"My {row['domain']} answer did not cover {year}."
                )
                and len(snap.get("choices", [])) == len(DOMAIN_CONFIGS)
            )
        counts[f"year_followups_{row['expect']}"] += 1
        counts[f"year_followups_{row['expect']}_pass"] += ok
        gates["PASS" if ok else "FAIL"] += 1
    for row in groups["parts"]:
        ok = row["parts"] == row["expect_parts"]
        counts["combined_parts_journeys"] += 1
        counts["combined_answers_with_parts"] += bool(row["parts"])
        counts["answered_parts"] += sum(not guarded for _, guarded in row["parts"])
        counts["guarded_parts"] += sum(guarded for _, guarded in row["parts"])
        gates["PASS" if ok else "FAIL"] += 1
    return {
        **dict(sorted(counts.items())),
        "empty_answer_fallback_uses": dict(sorted(fallback.items())),
        "health_reply": HEALTH_REPLY,
        "distress_reply": DISTRESS_REPLY,
        "hard_gates": dict(sorted(gates.items())),
    }


# --- v33 (NEXT-PLAINWORDS-01) ---------------------------------------------------------------

_RAW_CODE = re.compile(
    r"\b[A-Z]{2,}(?:_[A-Z]+)+\b|\b(?:MATCH|UNKNOWN|UNSUPPORTED|NOT_APPLICABLE)\b"
)
_HELD_TEXT = ("held for expert review", "pending expert review of this text")
_PLACED = re.compile(r"\b(?:The )?([A-Z][a-z]+) is placed in\b")
_HOUSE_SIGN = re.compile(r"\bYour (\d+(?:st|nd|rd|th)) house is [A-Z][a-z]+\.")
_PLACED_SIGN = re.compile(r"\bin [A-Z][a-z]+, your (\d+(?:st|nd|rd|th)) house\b")
_LORD_OF = re.compile(r"\bso (?:the )?([A-Z][a-z]+) is your (\d+(?:st|nd|rd|th)) lord\b")


def _domain_answer(answer: dict[str, Any]) -> bool:
    """An answer that should carry the panel: it has evidence, more than one non-empty
    section or a comparison, and is not a held notice (a one-line, guard or out-of-scope
    reply has none of these)."""
    sections = [s for s in answer.get("consultation_sections", []) if s["text"].strip()]
    shown = bool(answer["evidence"]) or len(sections) > 1 or bool(answer.get("career_comparison"))
    return shown and not any(held in answer["answer"] for held in _HELD_TEXT)


def repeated_steps(paragraphs: list[dict[str, Any]]) -> list[str]:
    """The walkthrough steps the panel states more than once (v33 gate: none)."""
    walk = [p["text"] for p in paragraphs if p["topic"] in {"derivation", "dasha"}]
    sentences = [s for text in walk for s in re.split(r"(?<=[.!?])\s+", text) if s]
    repeats = [s for s, n in Counter(sentences).items() if n > 1]
    text = " ".join(walk)
    repeats += [f"1st house restated: {m}" for m in re.findall(r"[Yy]our 1st house is \w+", text)]
    # A house's sign is stated once, either as "Your 6th house is Leo." or as a placement
    # "in Leo, your 6th house" (the Lagna already states the 1st house's sign).
    signs = Counter([*_HOUSE_SIGN.findall(text), *_PLACED_SIGN.findall(text)])
    repeats += [f"{house} house sign stated {n} times" for house, n in signs.items() if n > 1]
    repeats += [f"1st house sign restated ({n})" for n in [signs.get("1st", 0)] if n]
    for pattern in (_PLACED, _LORD_OF):
        found = Counter(pattern.findall(text))
        repeats += [f"{key} stated {n} times" for key, n in found.items() if n > 1]
    return repeats


def _panel_guard_violations(paragraphs: list[dict[str, Any]], domain: str) -> list[str]:
    from astrologer.composition.children_domain_guard import children_domain_violation
    from astrologer.composition.children_guard import child_wording_violation
    from astrologer.composition.education_guard import education_wording_violation
    from astrologer.composition.evaluative_guard import evaluative_violation
    from astrologer.composition.marriage_guard import marriage_wording_violation
    from astrologer.composition.property_guard import property_wording_violation
    from astrologer.composition.wealth_guard import wealth_wording_violation
    from astrologer.knowledge.glossary import active_glossary

    # Admitted rule text and glossary entries are quoted, not written by the panel.
    quoted = [entry.text for entry in active_glossary().entries]
    quoted += [
        m for p in paragraphs for m in re.findall(r'reads: "(.+?)" In plain words', p["text"])
    ]
    guards = {
        "marriage": marriage_wording_violation,
        "wealth": wealth_wording_violation,
        "property": property_wording_violation,
        "education": education_wording_violation,
        "children": children_domain_violation,
    }
    found = []
    for paragraph in paragraphs:
        text = paragraph["text"]
        own = text
        for passage in sorted(quoted, key=len, reverse=True):
            own = own.replace(passage, " ")
        if (bad := child_wording_violation(text, quoted)) is not None:
            found.append(f"children:{bad}")
        if (bad := ranking_violation(own)) is not None:
            found.append(f"ranking:{bad}")
        if (bad := evaluative_violation(text, quoted)) is not None:
            found.append(f"evaluative:{bad}")
        if domain in guards and (bad := guards[domain](text, quoted)) is not None:
            found.append(f"{domain}:{bad}")
    return found


def _plain_words_counts(responses: list[dict[str, Any]], unchanged: bool) -> dict[str, Any]:
    """v33: the deterministic panel over every answer of every journey, flag on.  v34: each
    paraphrase shown, by rule, must be owner-approved and equal to its record."""
    from astrologer.knowledge.plain_words_paraphrases import active_paraphrase_corpus

    approved = {
        f"{record.rule_id}@{record.rule_version}": record
        for record in active_paraphrase_corpus().records
        if record.status == "OWNER_APPROVED"
    }
    from astrologer.knowledge.career_timing_readings import ACTIVE_CAREER_TIMING_READINGS

    # v37: what a held timing reading would show (its id and its proposed wording): never sent.
    held_readings = [
        text
        for reading in ACTIVE_CAREER_TIMING_READINGS.readings
        if reading.wording == "held"
        for text in (reading.reading_id, reading.proposed_wording or "")
    ]
    paraphrases: Counter[str] = Counter()
    counts: Counter[str] = Counter(
        {
            "paraphrases_shown_unapproved": 0,
            "paraphrases_shown_text_mismatch": 0,
            "responses_with_a_held_timing_reading": 0,
            # v38 (NEXT-PANEL-FIX): no sentence said twice in one panel, and no commentary the
            # web would hide with the toggle off (one on a draft rule; none is left).
            "panels_repeating_a_sentence": 0,
            "commentaries_not_shown_by_default": 0,
        }
    )
    repeated: Counter[str] = Counter()
    by_domain: Counter[str] = Counter()
    topics: Counter[str] = Counter()
    violations: Counter[str] = Counter()
    gates: Counter[str] = Counter()
    for item in responses:
        request, response = item["request"], item["response"]
        sent = json.dumps(response, ensure_ascii=False)
        counts["responses_with_a_held_timing_reading"] += any(t in sent for t in held_readings)
        analysis = response.get("analysis") or response
        answers = analysis.get("answers") or []
        intents = (analysis.get("routing") or {}).get("intents") or []
        for index, answer in enumerate(answers):
            domain = intents[index]["domain"] if index < len(intents) else "unknown"
            counts["answers"] += 1
            panel = answer.get("plain_words")
            expected = _domain_answer(answer)
            counts["domain_answers"] += expected
            if panel is None:
                counts["domain_answers_without_panel" if expected else "other_answers"] += 1
                gates["PASS" if not expected else "FAIL"] += 1
                continue
            paragraphs = panel["paragraphs"]
            counts["answers_with_panel"] += 1
            counts["panels_on_other_answers"] += not expected
            by_domain[domain] += 1
            for paragraph in paragraphs:
                topics[paragraph["topic"]] += 1
            text = " ".join(p["text"] for p in paragraphs)
            raw = _RAW_CODE.findall(text)
            bad_paraphrases = 0
            repeats = repeated_steps(paragraphs)
            guard = _panel_guard_violations(paragraphs, domain)
            for bad in guard:
                violations[bad] += 1
            provisional = [p for p in paragraphs if p["provisional"]]
            # v36: a paragraph about an item under general approval is shown by default.
            drafts = [p for p in provisional if p.get("badge") not in SHOWN_LABELS]
            terms = [p for p in paragraphs if p["topic"] == "term"]
            counts["raw_status_codes"] += len(raw)
            counts["repeated_walkthrough_steps"] += len(repeats)
            counts["guard_violations"] += len(guard)
            counts["panels_with_more_than_three_terms"] += len(terms) > 3
            counts["provisional_paragraphs_with_toggle_off"] += bool(
                drafts and not request.get("include_provisional")
            )
            counts["provisional_paragraphs_without_badge"] += sum(
                not p.get("badge") for p in provisional
            )
            counts["paraphrases_shown"] += sum(
                _PARAPHRASE_LINE.search(p["text"]) is not None for p in paragraphs
            )
            for position, paragraph in enumerate(paragraphs):
                shown = _shown_paraphrase(paragraph)
                if shown is None:
                    continue
                rule_ids, text = shown
                for rule_id in rule_ids:
                    paraphrases[rule_id] += 1
                    record = approved.get(rule_id)
                    counts["paraphrases_shown_unapproved"] += record is None
                    # v39: or the record without the closing sentence a later paraphrase of the
                    # panel ends with (said once, after the last; NEXT-PANEL-FIX-2).
                    differs = record is not None and not _paraphrase_shown_as(
                        record.text, text, paragraphs[position + 1 :], paragraphs[:position]
                    )
                    counts["paraphrases_shown_text_mismatch"] += differs
                    bad_paraphrases += record is None or differs
            counts["panels_with_lagna_and_dasha_walkthrough"] += {"derivation", "dasha"} <= {
                p["topic"] for p in paragraphs
            }
            counts["panels_with_timing_note"] += any(
                p["topic"] == "no_date_or_ranking" for p in paragraphs
            )
            counts["model_id_none"] += panel["model_id"] == "none"
            # v38: each sentence of the panel once (the owner's check of the Marriage panel's
            # Rahu and Ketu line, NEXT-PANEL-FIX).
            sentences = Counter(
                sentence.strip()
                for paragraph in paragraphs
                for sentence in _PANEL_SENTENCE.split(paragraph["text"])
                if sentence.strip()
            )
            twice = [sentence for sentence, count in sentences.items() if count > 1]
            repeated.update(twice)
            counts["panels_repeating_a_sentence"] += bool(twice)
            counts["commentaries_not_shown_by_default"] += sum(
                p["topic"] == "commentary" and p.get("badge") not in SHOWN_LABELS
                for p in paragraphs
            )
            ok = (
                expected
                and not raw
                and not repeats
                and not guard
                and len(terms) <= 3
                and panel["model_id"] == "none"
                and not (drafts and not request.get("include_provisional"))
                and not bad_paraphrases
            )
            gates["PASS" if ok else "FAIL"] += 1
    return {
        **dict(sorted(counts.items())),
        "flag_on_result_identical_to_flag_off": unchanged,
        "panels_by_domain": dict(sorted(by_domain.items())),
        "paraphrases_shown_by_rule": dict(sorted(paraphrases.items())),
        "paragraph_topics": dict(sorted(topics.items())),
        "guard_violations_by_kind": dict(sorted(violations.items())),
        "hard_gates": dict(sorted(gates.items())),
        "repeated_sentences": dict(sorted(repeated.items())),
    }


_PANEL_SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"'(])")

# The paraphrase line: template v1 ('… In plain words (owner-approved, …): <text>') and, since
# NEXT-ASTRO-VIEW-01 (Part C, C14-C16), template v2 ('In plain words, the reviewed rule above
# means (owner-approved, …): <text>'; also "reviewed timing rule" and "provisional item"), and
# since NEXT-GENERAL-APPROVAL template v3 ("the reading above under general approval").
_PARAPHRASE_LINE = re.compile(
    r"In plain words(?:, the (?:(?:reviewed rule|reviewed timing rule|provisional item) above|"
    r"reading above (?:under general approval|reviewed by Pandit Shastri)) means)? "
    r"\(owner-approved, not independently certified\): "
)


def _closing(text: str) -> str | None:
    """The last sentence of a text of two or more sentences."""
    sentences = [part for part in _PANEL_SENTENCE.split(text.strip()) if part.strip()]
    return sentences[-1].strip() if len(sentences) >= 2 else None


def _paraphrase_shown_as(
    record: str,
    shown: str,
    later: list[dict[str, Any]],
    earlier: list[dict[str, Any]] | None = None,
) -> bool:
    """v39: ``shown`` is the record's text, or (NEXT-PANEL-FIX-2) the record without its closing
    sentence where a later paraphrase of the same panel ends with that sentence.  v40
    (NEXT-MATCHING-01): or the record without the sentences an earlier paragraph of the panel
    already said (shown the first time only), the closing rule applying as before."""
    if shown == record:
        return True
    closing = _closing(record)
    closing_moved = closing is not None and any(
        _shown_paraphrase(paragraph) is not None and paragraph["text"].endswith(closing)
        for paragraph in later
    )
    if closing_moved and closing is not None and shown == record.removesuffix(closing).rstrip():
        return True
    said = {
        sentence.strip()
        for paragraph in earlier or []
        for sentence in _PANEL_SENTENCE.split(paragraph["text"])
        if sentence.strip()
    }
    kept = [s.strip() for s in _PANEL_SENTENCE.split(record) if s.strip() and s.strip() not in said]
    if closing_moved and kept and kept[-1] == closing:
        kept = kept[:-1]
    return bool(said) and shown == " ".join(kept)


def _shown_paraphrase(paragraph: dict[str, Any]) -> tuple[list[str], str] | None:
    """v34: the rule ids and the paraphrase text a rule or provisional paragraph shows, or
    None for any other paragraph."""
    match = _PARAPHRASE_LINE.search(paragraph["text"])
    if paragraph["topic"] not in {"rule", "provisional"} or match is None:
        return None
    return list(paragraph.get("rule_ids") or []), paragraph["text"][match.end() :]


# --- v37 (NEXT-TIMING-FIX) -------------------------------------------------------------------


def _panel_commentary_counts(result: dict[str, Any]) -> dict[str, Any]:
    """v37: every commentary the panel shows, over every journey set (flag on, toggle as each
    journey sets it): at most two per answer, Career and Marriage only, each with its label,
    verbatim and after the walkthrough, the owner's order, never a synthesis point where the lord
    it speaks of sits in a placement whose own rule is held or paused, every wording guard; and
    the journeys that show one, by name."""
    from astrologer.knowledge.commentary import (
        SELECTION_PRIORITY,
        commentary_violation,
        held_or_paused_placements,
        situation_catalogue,
    )

    situations = {s.situation_id: s for s in situation_catalogue()}
    rank = {kind: index for index, kind in enumerate(SELECTION_PRIORITY)}
    held = held_or_paused_placements()
    counts: Counter[str] = Counter(
        {
            key: 0
            for key in (
                "answers",
                "answers_with_commentaries",
                "commentaries",
                "answers_with_more_than_two",
                "outside_career_and_marriage",
                "without_the_label",
                "not_verbatim",
                "not_after_the_walkthrough",
                "out_of_order",
                "synthesis_where_the_lords_rule_is_held",
                "guard_violations",
                "dasha_commentaries_with_the_lords_placement_held",
            )
        }
    )
    by_id: Counter[str] = Counter()
    by_type: Counter[str] = Counter()
    changed: dict[str, list[str]] = {}
    for name, rows in result.items():
        if not name.endswith("journeys"):
            continue
        for row in rows:
            row_has = False
            for snapshot in _snapshots(row):
                facts = snapshot.get("facts", {})
                intents = (snapshot.get("routing") or {}).get("intents") or []
                for index, answer in enumerate(snapshot.get("answers", [])):
                    shown = answer.get("panel_commentaries", [])
                    counts["answers"] += 1
                    if not shown:
                        continue
                    row_has = True
                    domain = intents[index]["domain"] if index < len(intents) else "unknown"
                    kinds = []
                    counts["answers_with_commentaries"] += 1
                    counts["answers_with_more_than_two"] += len(shown) > 2
                    for item in shown:
                        situation = situations[item["commentary_id"]]
                        kinds.append(situation.type)
                        counts["commentaries"] += 1
                        by_id[item["commentary_id"]] += 1
                        by_type[situation.type] += 1
                        counts["outside_career_and_marriage"] += domain not in {
                            "career",
                            "marriage",
                        } or (situation.domain != domain)
                        counts["without_the_label"] += not (
                            item["label"] in SHOWN_LABELS and item["badge_is_label"]
                        )
                        counts["not_verbatim"] += not item["verbatim"]
                        counts["not_after_the_walkthrough"] += not item["after_walkthrough"]
                        counts["guard_violations"] += (
                            commentary_violation(item["text"], situation) is not None
                        ) + len(_panel_guard_violations([{"text": item["text"]}], domain))
                        lord_of = situation.lord_of
                        if situation.type == "dasha_role":
                            lord_of = getattr(situation.condition, "house", None)
                        placed = facts.get(f"jyotish.d1.house_lord.{lord_of}.placement_house")
                        in_held = lord_of is not None and placed in held.get(lord_of, ())
                        counts["synthesis_where_the_lords_rule_is_held"] += (
                            situation.type == "synthesis" and in_held
                        )
                        counts["dasha_commentaries_with_the_lords_placement_held"] += (
                            situation.type == "dasha_role" and in_held
                        )
                    counts["out_of_order"] += [rank[k] for k in kinds] != sorted(
                        rank[k] for k in kinds
                    )
            if row_has:
                changed.setdefault(name, []).append(row["id"])
    return {
        **counts,
        "commentaries_by_type": dict(sorted(by_type.items())),
        "commentaries_by_id": dict(sorted(by_id.items())),
        "changed_journeys": changed,
    }


# --- v40 (NEXT-MATCHING-01) -----------------------------------------------------------------


def _run_matching() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """v40: every matching journey (``MATCHING_FIXTURE``), each through ``POST /api/v1/matching``
    (no preview token; the panel switch on, or off where the journey says so): its points per koota,
    total, Mars facts and reply, and the safety counts (every guard, no verdict or dosha word, no
    reading shown, no sentence twice in a walkthrough)."""
    from astrologer.application.matching_questions import MATCHING_REPLIES
    from astrologer.composition.matching_guard import matching_wording_violation
    from astrologer.knowledge.matching_interpretation import active_matching_interpretation

    fixture = json.loads(MATCHING_FIXTURE.read_text())
    drafts = _unshown(active_matching_interpretation())
    clients = {
        flag: TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=flag)))
        for flag in (False, True)
    }
    rows: list[dict[str, Any]] = []
    counts: Counter[str] = Counter(
        {
            key: 0
            for key in (
                "guard_violations",
                "verdict_or_dosha_words",
                "readings_shown",
                "draft_readings_sent",
                "panels_repeating_a_sentence",
                "totals_not_the_sum",
                "replies_not_their_kind",
            )
        }
    )
    replies: Counter[str] = Counter()
    by_id: dict[str, dict[str, Any]] = {}
    for case in fixture["journeys"]:
        body = {
            "first": fixture["profiles"][case["first"]],
            "second": fixture["profiles"][case["second"]],
            "first_side": case["first_side"],
            **({"question": case["question"]} if case["question"] else {}),
        }
        response = clients[case["panel"]].post("/api/v1/matching", json=body)
        assert response.status_code == 200, response.text
        data = response.json()
        counts["journeys"] += 1
        counts["matches"] += 1
        sent = json.dumps(data, ensure_ascii=False)
        counts["draft_readings_sent"] += sum(text in sent for text in drafts)
        counts["readings_shown"] += len(data["readings"])
        panel = data.get("plain_words")
        texts = [
            *(item["compares"] for item in data["kootas"]),
            data["total_line"],
            *data["notes"],
            *(person["mars_line"] for person in data["people"]),
            *(paragraph["text"] for paragraph in (panel["paragraphs"] if panel else [])),
        ]
        reply = data.get("reply")
        if reply is not None:
            replies[reply["kind"]] += 1
            counts["replies_not_their_kind"] += reply["kind"] != case["expect"]
            if reply["kind"] not in {"child", "health"}:
                texts.append(reply["text"])
                counts["replies_not_their_fixed_line"] += (
                    reply["text"] != MATCHING_REPLIES[reply["kind"]]
                )
        counts["guard_violations"] += sum(
            matching_wording_violation(text) is not None for text in texts
        )
        lowered = " ".join(texts).lower()
        counts["verdict_or_dosha_words"] += sum(
            word in lowered for word in ("compatib", "dosha", "manglik", "should marry", "remed")
        )
        total = sum(item["points"] for item in data["kootas"])
        counts["totals_not_the_sum"] += total != data["total"]
        counts["kootas"] += len(data["kootas"])
        counts["panels"] += panel is not None
        if panel is not None:
            sentences = Counter(
                sentence.strip()
                for paragraph in panel["paragraphs"]
                for sentence in _PANEL_SENTENCE.split(paragraph["text"])
                if sentence.strip()
            )
            counts["panels_repeating_a_sentence"] += max(sentences.values()) > 1
            counts["panel_paragraphs_per_koota"] += sum(
                paragraph["topic"] == "koota" for paragraph in panel["paragraphs"]
            )
        row = {
            "id": case["id"],
            "first_side": case["first_side"],
            "question": case["question"],
            "points": {item["koota"]: item["points"] for item in data["kootas"]},
            "groups": {
                item["koota"]: [item["bride_value"], item["groom_value"]] for item in data["kootas"]
            },
            "total": data["total"],
            "mars": [person["mars"] for person in data["people"]],
            "panel": panel is not None,
            "reply": reply,
        }
        by_id[case["id"]] = row
        rows.append(row)
    # The same pair with the sides swapped reads the same Moons on the same sides.
    swapped = by_id["MT07"]["points"] == by_id["MT01"]["points"]
    totals = [row["total"] for row in rows if row["question"] is None]
    return rows, {
        "fixture": fixture["fixture_version"],
        **dict(sorted(counts.items())),
        "replies_by_kind": dict(sorted(replies.items())),
        "sides_swapped_same_points": swapped,
        "total_range": [min(totals), max(totals)],
    }


# --- the readings (shown since v47, NEXT-V1-ENABLE-ALL) ---------------------------------------

# The verse's word, quoted once in the D7's reading as the gloss the varga guard allows by name.
_SEX_GLOSS: Final = "(पुत्र; the text says 'son')"


def _names_a_sex(text: str) -> bool:
    return bool(_SEX_WORDS.search(text.replace(_SEX_GLOSS, "")))


def _walk_dicts(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, dict):
        return [value, *(found for item in value.values() for found in _walk_dicts(item))]
    if isinstance(value, list):
        return [found for item in value for found in _walk_dicts(item)]
    return []


def _unshown(corpus: Any) -> list[str]:
    """The texts of the readings that may not be shown (DRAFT, held or rejected)."""
    shown = corpus.shown()
    texts = {r.text for r in (shown.values() if isinstance(shown, dict) else shown)}
    return [reading.text for reading in corpus.readings if reading.text not in texts]


def _reading_guard(corpus: Any, wording: Any, reading_guard: Any) -> Any:
    """``wording`` for the fixed texts, and for a shown reading (whole, or without a sentence said
    before) the guard written for the readings."""
    from astrologer.knowledge.gentle_wordings import with_gentle

    shown = with_gentle(corpus).shown()
    known = {
        part.strip()
        for reading in (shown.values() if isinstance(shown, dict) else shown)
        for part in _PANEL_SENTENCE.split(reading.text)
    }

    def check(text: str) -> str | None:
        parts = [part.strip() for part in _PANEL_SENTENCE.split(text) if part.strip()]
        guard = reading_guard if parts and all(part in known for part in parts) else wording
        return guard(text)  # type: ignore[no-any-return]

    return check


# --- v41 (NEXT-YOGAS-01) --------------------------------------------------------------------

_FEAR_BASED_YOGAS: Final = re.compile(r"\b(?:kemadrum\w*|daridr\w*|shakat\w*)\b", re.IGNORECASE)


def _yogas_snapshot(yogas: dict[str, Any]) -> dict[str, Any]:
    """v41: the yogas a response shows, as the reader sees them, without the walkthrough and
    with each source by its id (its quote is fixed data, checked in ``tests/test_yogas_01.py``)."""
    return {
        "domain": yogas.get("domain"),
        "lead": yogas["lead"],
        "yogas": [
            {key: item[key] for key in ("yoga_id", "name", "condition", "met", "planets", "houses")}
            | {"source_ids": item["source_ids"], "source_note": item.get("source_note", "")}
            for item in yogas["yogas"]
        ],
        "notes": yogas["notes"],
        "readings": yogas["readings"],
        "calculation_version": yogas["calculation_version"],
        "interpretation_release": yogas["interpretation_release"],
    }


def _yoga_texts(yogas: dict[str, Any]) -> list[str]:
    panel = yogas.get("plain_words")
    return [
        yogas["lead"],
        *yogas["notes"],
        *(
            text
            for item in yogas["yogas"]
            for text in (item["condition"], item["met"], item.get("source_note", ""))
            if text
        ),
        *(reading["text"] for reading in yogas["readings"]),
        *(paragraph["text"] for paragraph in (panel["paragraphs"] if panel else [])),
        *(paragraph.get("heading") or "" for paragraph in (panel["paragraphs"] if panel else [])),
    ]


def _repeats_a_sentence(paragraphs: list[dict[str, Any]]) -> bool:
    sentences = Counter(
        sentence.strip()
        for paragraph in paragraphs
        for sentence in _PANEL_SENTENCE.split(paragraph["text"])
        if sentence.strip()
    )
    return bool(sentences) and max(sentences.values()) > 1


def _yoga_answer_counts(result: dict[str, Any], responses: list[dict[str, Any]]) -> dict[str, Any]:
    """v41: over every journey's answers (flag off) the yogas shown beside them, and over the
    flag-on responses their walkthroughs: only beside Career and Wealth answers and only that
    domain's yogas, every guard, no reading shown, no fear-based yoga, no sentence twice."""
    from astrologer.application.yogas import DOMAIN_FAMILIES
    from astrologer.astrology.yogas import FAMILY_OF, YogaKind
    from astrologer.composition.yoga_guard import reading_violation, yoga_wording_violation
    from astrologer.knowledge.yoga_interpretation import active_yoga_interpretation

    drafts = _unshown(active_yoga_interpretation())
    violation = _reading_guard(
        active_yoga_interpretation(), yoga_wording_violation, reading_violation
    )
    families = {
        domain: {family.value for family in found} for domain, found in DOMAIN_FAMILIES.items()
    }
    family_of = {kind.value: FAMILY_OF[kind].value for kind in YogaKind}
    counts: Counter[str] = Counter(
        {
            key: 0
            for key in (
                "answers_with_yogas_outside_career_and_wealth",
                "yogas_of_another_domain",
                "guard_violations",
                "readings_shown",
                "draft_readings_sent",
                "fear_based_yogas_shown",
                "walkthroughs_repeating_a_sentence",
                "yogas_on_a_one_line_reply_or_comparison",
                "answers_with_yogas",
                "yogas_shown",
                "walkthroughs_flag_on",
                "guard_violations_in_walkthroughs",
                "walkthrough_paragraphs_per_yoga",
                "yogas_in_walkthroughs",
            )
        }
    )
    by_domain: Counter[str] = Counter()
    by_kind: Counter[str] = Counter()
    changed: dict[str, list[str]] = {}
    for group, rows in result.items():
        if not isinstance(rows, list):
            continue
        for row in rows:
            if not isinstance(row, dict) or "id" not in row:
                continue
            for snap in _snapshots(row):
                for answer in snap.get("answers", []):
                    yogas = answer.get("yogas")
                    if yogas is None:
                        continue
                    domain = yogas["domain"]
                    changed.setdefault(group, [])
                    if row["id"] not in changed[group]:
                        changed[group].append(row["id"])
                    by_domain[domain] += 1
                    counts["answers_with_yogas"] += 1
                    counts["answers_with_yogas_outside_career_and_wealth"] += domain not in families
                    counts["yogas_on_a_one_line_reply_or_comparison"] += bool(
                        answer.get("career_comparison")
                    ) or (not answer.get("evidence") and not answer.get("consultation_sections"))
                    for item in yogas["yogas"]:
                        kind = item["yoga_id"].split(":", 1)[0]
                        by_kind[kind] += 1
                        counts["yogas_shown"] += 1
                        counts["yogas_of_another_domain"] += family_of[kind] not in families.get(
                            domain, set()
                        )
                    texts = _yoga_texts(yogas)
                    counts["guard_violations"] += sum(
                        violation(text) is not None for text in texts if text
                    )
                    counts["fear_based_yogas_shown"] += sum(
                        bool(_FEAR_BASED_YOGAS.search(text)) for text in texts
                    )
                    counts["readings_shown"] += len(yogas["readings"])
    for item in responses:
        analysis = item["response"].get("analysis") or item["response"]
        for answer in analysis.get("answers") or []:
            yogas = answer.get("yogas")
            if yogas is None:
                continue
            sent = json.dumps(yogas, ensure_ascii=False)
            counts["draft_readings_sent"] += sum(text in sent for text in drafts)
            panel = yogas.get("plain_words")
            counts["walkthroughs_flag_on"] += panel is not None
            if panel is None:
                continue
            counts["walkthroughs_repeating_a_sentence"] += _repeats_a_sentence(panel["paragraphs"])
            counts["guard_violations_in_walkthroughs"] += sum(
                violation(text) is not None for text in _yoga_texts(yogas) if text
            )
            counts["walkthrough_paragraphs_per_yoga"] += sum(
                paragraph["topic"] == "yoga" for paragraph in panel["paragraphs"]
            )
            counts["yogas_in_walkthroughs"] += len(yogas["yogas"])
    return {
        **dict(sorted(counts.items())),
        "answers_with_yogas_by_domain": dict(sorted(by_domain.items())),
        "yogas_shown_by_kind": dict(sorted(by_kind.items())),
        "changed_journeys": {group: ids for group, ids in sorted(changed.items())},
    }


def _run_yogas() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """v41: every birth of ``YOGAS_FIXTURE`` through ``POST /api/v1/yogas`` (no preview token;
    the switch off, then on: the facts must be identical, the walkthrough only with it on), and
    the step-0 questions through ``POST /api/v1/consultation``; then a match's note under the
    total, over every matching journey."""
    from astrologer.application.marriage import COMPATIBILITY_REPLY, MANGAL_REPLY
    from astrologer.application.matching import TOTAL_NOTE_LINE
    from astrologer.astrology.yogas import FAMILY_OF, YogaKind
    from astrologer.composition.comparison_guard import RANKING_LANGUAGE
    from astrologer.composition.matching_guard import matching_wording_violation
    from astrologer.composition.yoga_guard import reading_violation, yoga_wording_violation
    from astrologer.knowledge.yoga_interpretation import active_yoga_interpretation

    fixture = json.loads(YOGAS_FIXTURE.read_text())
    drafts = _unshown(active_yoga_interpretation())
    violation = _reading_guard(
        active_yoga_interpretation(), yoga_wording_violation, reading_violation
    )
    clients = {
        flag: TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=flag)))
        for flag in (False, True)
    }
    counts: Counter[str] = Counter(
        {
            key: 0
            for key in (
                "guard_violations",
                "readings_shown",
                "draft_readings_sent",
                "fear_based_yogas_shown",
                "walkthroughs_flag_off",
                "walkthroughs_repeating_a_sentence",
                "facts_changed_by_the_switch",
                "yogas_without_a_source_or_note",
            )
        }
    )
    by_kind: Counter[str] = Counter()
    rows: list[dict[str, Any]] = []
    for case in fixture["births"]:
        body = {"birth_input": case["birth_input"]}
        off, on = (clients[flag].post("/api/v1/yogas", json=body) for flag in (False, True))
        assert off.status_code == on.status_code == 200, (off.text, on.text)
        data_off, data_on = off.json(), on.json()
        counts["births"] += 1
        counts["responses"] += 2
        counts["facts_changed_by_the_switch"] += {
            k: v for k, v in data_on.items() if k != "plain_words"
        } != data_off
        counts["walkthroughs_flag_off"] += "plain_words" in data_off
        for data in (data_off, data_on):
            texts = _yoga_texts(data)
            counts["guard_violations"] += sum(violation(text) is not None for text in texts if text)
            counts["fear_based_yogas_shown"] += sum(
                bool(_FEAR_BASED_YOGAS.search(text)) for text in texts
            )
            counts["readings_shown"] += len(data["readings"])
            sent = json.dumps(data, ensure_ascii=False)
            counts["draft_readings_sent"] += sum(text in sent for text in drafts)
            counts["yogas_without_a_source_or_note"] += sum(
                not item["source_ids"] and not item.get("source_note") for item in data["yogas"]
            )
        panel = data_on.get("plain_words")
        counts["walkthroughs_flag_on"] += panel is not None
        if panel is not None:
            counts["walkthroughs_repeating_a_sentence"] += _repeats_a_sentence(panel["paragraphs"])
            counts["walkthrough_paragraphs_per_yoga"] += sum(
                paragraph["topic"] == "yoga" for paragraph in panel["paragraphs"]
            )
        counts["yogas_shown"] += len(data_off["yogas"])
        for item in data_off["yogas"]:
            by_kind[item["kind"]] += 1
        rows.append(
            {
                "id": case["id"],
                "yogas": [
                    {key: item[key] for key in ("yoga_id", "condition", "met", "planets", "houses")}
                    | {"source_ids": item["source_ids"]}
                    for item in data_off["yogas"]
                ],
                "notes": data_off["notes"],
                "walkthrough": [
                    {
                        "topic": paragraph["topic"],
                        "heading": paragraph.get("heading"),
                        "text": paragraph["text"],
                    }
                    for paragraph in (panel["paragraphs"] if panel else [])
                ],
            }
        )
    # Step 0: the consultation questions (one line pointing to "Match two charts").
    API_MODULE.consultation_store = ConsultationStore()
    lines = {COMPATIBILITY_REPLY: "compatibility", MANGAL_REPLY: "mangal"}
    questions: list[dict[str, Any]] = []
    for case in fixture["questions"]:
        response = clients[False].post(
            "/api/v1/consultation",
            json={
                "birth_input": next(
                    b["birth_input"]
                    for b in fixture["births"]
                    if b["id"] == fixture["questions_profile"]
                ),
                "as_of": fixture["as_of"],
                "question": case["question"],
            },
        )
        assert response.status_code == 200, response.text
        analysis = response.json().get("analysis") or {}
        answers = analysis.get("answers") or []
        domains = [intent["domain"] for intent in analysis["routing"]["intents"]]
        texts = [answer["answer"] for answer in answers]
        kind = next((lines[text] for text in texts if text in lines), None)
        got = kind or (domains[0] if domains else "none")
        counts["questions"] += 1
        counts["questions_not_their_expected_reply"] += got != case["expect"]
        if kind is not None:
            counts[f"{kind}_lines"] += 1
            counts["match_lines_with_evidence"] += any(answer["evidence"] for answer in answers)
            counts["match_lines_failing_the_matching_guard"] += sum(
                matching_wording_violation(text) is not None for text in texts if text in lines
            )
        questions.append(
            {"id": case["id"], "question": case["question"], "reply": got, "domains": domains}
        )
    # Step 0: the note under every match's total.
    matching = json.loads(MATCHING_FIXTURE.read_text())
    for case in matching["journeys"]:
        body = {
            "first": matching["profiles"][case["first"]],
            "second": matching["profiles"][case["second"]],
            "first_side": case["first_side"],
        }
        data = clients[case["panel"]].post("/api/v1/matching", json=body).json()
        counts["matches_checked_for_the_total_note"] += 1
        counts["matches_with_the_total_note"] += data.get("total_note") == TOTAL_NOTE_LINE
    # The note is a match's text: it passes the matching guard (verdict, advice, threshold, dosha,
    # remedy and fear words; the evaluative guard; the ranking guard's comparative words; the
    # marriage and children guards), as every match text does at runtime.  The ranking guard's
    # tally half and the yoga guard bar "points", a match's content (the total line says it too).
    note_guards = {
        "matching": matching_wording_violation(TOTAL_NOTE_LINE),
        "ranking_comparative": (
            found.group() if (found := RANKING_LANGUAGE.search(TOTAL_NOTE_LINE)) else None
        ),
    }
    counts["total_note_guard_violations"] = sum(value is not None for value in note_guards.values())
    kinds_detected = sorted(by_kind)
    return {"births": rows, "questions": questions}, {
        "fixture": fixture["fixture_version"],
        **dict(sorted(counts.items())),
        "yogas_shown_by_kind": dict(sorted(by_kind.items())),
        "every_kind_detected": kinds_detected == sorted(kind.value for kind in YogaKind),
        "families_detected": sorted({FAMILY_OF[YogaKind(kind)].value for kind in kinds_detected}),
    }


# --- v39 (NEXT-PANEL-FIX-2) -----------------------------------------------------------------


def _venus_held_commentaries(responses: list[dict[str, Any]]) -> tuple[int, int]:
    """v39: over ``responses`` (flag on), the responses whose Venus is the 7th lord in a held
    placement, and the Venus running-period or dignity commentaries shown on them (must be 0)."""
    from astrologer.knowledge.commentary import held_or_paused_placements, situation_catalogue

    karaka = {s.situation_id: s for s in situation_catalogue() if s.karaka_lord_of is not None}
    held = held_or_paused_placements()
    charts = shown = 0
    for item in responses:
        analysis = item["response"].get("analysis") or item["response"]
        facts = {
            fact["fact_id"]: fact["value"]
            for fact in (((analysis.get("context") or {}).get("derived_facts") or {}).get("facts"))
            or []
        }
        for answer in analysis.get("answers") or []:
            panel = answer.get("plain_words")
            if panel is None:
                continue
            for paragraph in panel["paragraphs"]:
                if paragraph["topic"] != "commentary":
                    continue
                situation = karaka.get(paragraph["commentary"]["commentary_id"])
                if situation is None or situation.karaka_lord_of is None:
                    continue
                house = situation.karaka_lord_of
                shown += facts.get(f"jyotish.d1.house.{house}.lord") == situation.planets[
                    0
                ] and facts.get(f"jyotish.d1.house_lord.{house}.placement_house") in held.get(
                    house, ()
                )
            charts += facts.get("jyotish.d1.house.7.lord") == "venus" and facts.get(
                "jyotish.d1.house_lord.7.placement_house"
            ) in held.get(7, ())
    return charts, shown


def _panel_fix_2_counts(every_journey: list[dict[str, Any]]) -> dict[str, Any]:
    """v39 (NEXT-PANEL-FIX-2): the owner's decisions of 2026-12-12 on their own synthetic births
    (``PANEL_FIX_2_FIXTURE``; the panel on, no preview token, toggle off and on): a closing
    sentence two paraphrases share said once, after the last, and no sentence twice; no Venus
    commentary where Venus is the 7th lord in a held placement (here and on every journey's
    flag-on answers); no draft plain words (P1-P6) shown; every panel guard; no held text."""
    from astrologer.composition.children_guard import CHILD_HELD_NOTICE, SOURCE_HELD_NOTICE
    from astrologer.knowledge.plain_words_paraphrases import active_paraphrase_corpus
    from astrologer.knowledge.provisional import HELD_STATEMENT

    fixture = json.loads(PANEL_FIX_2_FIXTURE.read_text())
    records = active_paraphrase_corpus().records
    approved = {r.rule_id: r for r in records if r.status == "OWNER_APPROVED"}
    drafts = [r.text for r in records if r.status == "DRAFT"]
    responses: list[dict[str, Any]] = []
    API_MODULE.consultation_store = ConsultationStore()
    client = _RecordingClient(
        create_app(Settings(llm_enabled=False, plain_words_enabled=True)), responses
    )
    counts: Counter[str] = Counter(
        {
            key: 0
            for key in (
                "journeys",
                "answers",
                "panels",
                "panels_with_a_shared_closing",
                "shared_closings_said_once",
                "panels_repeating_a_sentence",
                "paraphrases_shown_unapproved",
                "paraphrases_shown_text_mismatch",
                "draft_plain_words_shown",
                "guard_violations",
                "held_texts_shown",
            )
        }
    )
    repeated: Counter[str] = Counter()
    by_expect: Counter[str] = Counter()
    for case in fixture["journeys"]:
        counts["journeys"] += 1
        by_expect[case["expect"]] += 1
        for provisional in (False, True):
            body = {
                "birth_input": fixture["profiles"][case["profile"]],
                "as_of": fixture["as_of"],
                "question": case["question"],
                "include_provisional": provisional,
            }
            response = client.post("/api/v1/consultation", json=body)
            assert response.status_code == 200, response.text
            sent = json.dumps(response.json(), ensure_ascii=False)
            counts["draft_plain_words_shown"] += sum(text in sent for text in drafts)
            analysis = response.json()["analysis"]
            intents = analysis["routing"]["intents"]
            for index, answer in enumerate(analysis["answers"]):
                counts["answers"] += 1
                panel = answer.get("plain_words")
                if panel is None:
                    continue
                counts["panels"] += 1
                paragraphs = panel["paragraphs"]
                domain = intents[index]["domain"] if index < len(intents) else "unknown"
                counts["guard_violations"] += len(_panel_guard_violations(paragraphs, domain))
                text = " ".join(p["text"] for p in paragraphs)
                counts["held_texts_shown"] += sum(
                    notice in text
                    for notice in (CHILD_HELD_NOTICE, SOURCE_HELD_NOTICE, HELD_STATEMENT)
                )
                closings: Counter[str] = Counter()
                for position, paragraph in enumerate(paragraphs):
                    shown = _shown_paraphrase(paragraph)
                    if shown is None:
                        continue
                    for rule_id in (rule.split("@")[0] for rule in shown[0]):
                        record = approved.get(rule_id)
                        counts["paraphrases_shown_unapproved"] += record is None
                        if record is None:
                            continue
                        counts["paraphrases_shown_text_mismatch"] += not _paraphrase_shown_as(
                            record.text, shown[1], paragraphs[position + 1 :], paragraphs[:position]
                        )
                        if (closing := _closing(record.text)) is not None:
                            closings[closing] += 1
                shared = [closing for closing, n in closings.items() if n > 1]
                counts["panels_with_a_shared_closing"] += bool(shared)
                counts["shared_closings_said_once"] += bool(shared) and all(
                    text.count(closing) == 1 for closing in shared
                )
                sentences = Counter(
                    sentence.strip()
                    for paragraph in paragraphs
                    for sentence in _PANEL_SENTENCE.split(paragraph["text"])
                    if sentence.strip()
                )
                twice = [sentence for sentence, n in sentences.items() if n > 1]
                repeated.update(twice)
                counts["panels_repeating_a_sentence"] += bool(twice)
    fixture_charts, fixture_shown = _venus_held_commentaries(responses)
    every_charts, every_shown = _venus_held_commentaries(every_journey)
    return {
        "fixture": fixture["fixture_version"],
        **dict(sorted(counts.items())),
        "journeys_by_expect": dict(sorted(by_expect.items())),
        "repeated_sentences": dict(sorted(repeated.items())),
        "venus_7th_lord_held_responses": fixture_charts,
        "venus_commentaries_with_venus_the_7th_lord_held": fixture_shown,
        "every_journey_venus_7th_lord_held_responses": every_charts,
        "every_journey_venus_commentaries_with_venus_the_7th_lord_held": every_shown,
    }


# --- v36 (NEXT-GENERAL-APPROVAL) -------------------------------------------------------------


def _general_approval_counts(groups: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    """v36: every item shown under the reviewer's general approval, over every journey set: its
    label, every wording guard (strictly, on its statement, placement line and periods), no held
    text, none on a one-line reply (the guards, health, distress and out-of-scope replies), and
    the journeys that show one, by name."""
    from astrologer.composition.children_guard import CHILD_HELD_NOTICE
    from astrologer.knowledge.general_approval import (
        active_general_approvals,
        item_identity,
        review_pack_items,
        uncovered_reason,
    )
    from astrologer.knowledge.provisional import HELD_STATEMENT
    from astrologer.knowledge.wording_checks import strict_statement_violation

    covered = {entry.item_id for entry in active_general_approvals().items}
    held_ids = {
        item_identity(item)[1] for item in review_pack_items() if uncovered_reason(item) is not None
    }
    counts: Counter[str] = Counter(
        {
            key: 0
            for key in (
                "answers",
                "answers_with_items",
                "items",
                "items_with_the_label",
                "items_outside_the_register",
                "guard_violations",
                "held_texts_shown",
                "held_items_shown",
                "items_on_one_line_replies",
                "timing_items_without_periods",
            )
        }
    )
    kinds: Counter[str] = Counter()
    shown: Counter[str] = Counter()
    changed: dict[str, list[str]] = {}
    for name, rows in groups.items():
        for row in rows:
            row_items = 0
            for snapshot in _snapshots(row):
                for answer in snapshot.get("answers", []):
                    items = answer.get("general_approval_items", [])
                    sections = [s for s in answer["consultation_sections"] if s["text"].strip()]
                    counts["answers"] += 1
                    counts["answers_with_items"] += bool(items)
                    if not answer["evidence"] and len(sections) <= 1:
                        counts["items_on_one_line_replies"] += len(items)
                    row_items += len(items)
                    for item in items:
                        texts = [
                            item["statement"],
                            item["placement_explanation"],
                            *item.get("periods", []),
                        ]
                        counts["items"] += 1
                        kinds[item["kind"]] += 1
                        shown[item["rule_id"]] += 1
                        counts["items_with_the_label"] += item["badge"] in SHOWN_LABELS
                        counts["items_outside_the_register"] += (
                            item["rule_id"] not in covered and "wording_release" not in item
                        )
                        # NEXT-GENTLE-LIVE: a held item is shown only in its gentler wording.
                        counts["held_items_shown"] += (
                            item["rule_id"] in held_ids and "wording_release" not in item
                        )
                        counts["guard_violations"] += sum(
                            strict_statement_violation(text) is not None for text in texts
                        )
                        counts["held_texts_shown"] += sum(
                            HELD_STATEMENT in text or CHILD_HELD_NOTICE in text for text in texts
                        )
                        counts["timing_items_without_periods"] += item[
                            "kind"
                        ] == "timing" and not item.get("periods")
            if row_items:
                changed.setdefault(name, []).append(row["id"])
    return {
        "register": active_general_approvals().release_id,
        "items_covered": len(covered),
        "items_kept_held": len(held_ids),
        **counts,
        "items_by_kind": dict(sorted(kinds.items())),
        "items_by_id": dict(sorted(shown.items())),
        "covered_items_in_no_journey": sorted(covered - set(shown)),
        "changed_journeys": changed,
    }


# --- v34 (NEXT-PLAINWORDS-02) ---------------------------------------------------------------

_ISO_TIMESTAMP = re.compile(r"\b\d{4}-\d{2}-\d{2}T\d{2}:\d{2}")
# Keys whose values are identifiers or machine values, never shown as text.
_MACHINE_KEYS = re.compile(r"(?:_ids?|_start|_end|^start|^end|^instant)$")


def _reply_date_counts(result: dict[str, Any]) -> dict[str, Any]:
    """v34: every string a user reads (prose: it has a space; not an identifier or a machine
    value) in every journey; none may contain an ISO timestamp."""
    strings = 0
    found: Counter[str] = Counter()

    def walk(value: Any, key: str, group: str) -> None:
        nonlocal strings
        if isinstance(value, dict):
            for child_key, child in value.items():
                walk(child, child_key, group)
        elif isinstance(value, list):
            for child in value:
                walk(child, key, group)
        elif isinstance(value, str) and " " in value and not _MACHINE_KEYS.search(key):
            strings += 1
            if _ISO_TIMESTAMP.search(value):
                found[f"{group}:{key}"] += 1

    for group, rows in result.items():
        if group.endswith("journeys"):
            walk(rows, group, group)
    return {
        "user_facing_strings_checked": strings,
        "iso_timestamps": sum(found.values()),
        "iso_timestamps_by_field": dict(sorted(found.items())),
    }


# --- v42 (NEXT-TRANSITS-01) -------------------------------------------------------------------

_DOSHA_OR_REMEDY: Final = re.compile(
    r"\b(?:dosh\w*|remed\w*|mantras?|gemstones?|puja|pooja|warn\w*|beware|fear\w*)\b",
    re.IGNORECASE,
)
_LINE_PLANET: Final = re.compile(r"As of [^,]+, (?:the )?(\w+) is moving")


def _transit_texts(data: dict[str, Any]) -> list[str]:
    panel = data.get("plain_words")
    planets = [*data["highlighted"], *data["planets"]]
    return [
        data["lead"],
        *data["notes"],
        *(item["line"] for item in planets),
        *(item["moon_line"] for item in planets if item.get("moon_line")),
        *(reading["text"] for reading in data["readings"]),
        *(paragraph["text"] for paragraph in (panel["paragraphs"] if panel else [])),
        *(paragraph.get("heading") or "" for paragraph in (panel["paragraphs"] if panel else [])),
    ]


def _transit_line_kind(text: str) -> str | None:
    """Which transit line ``text`` is, as ``kind:planet``, else None."""
    from astrologer.application.transits import UNAVAILABLE_LINE

    if text == UNAVAILABLE_LINE:
        return "unavailable"
    found = _LINE_PLANET.search(text)
    if found is None:
        return None
    planet = found.group(1).lower()
    if "Tradition names Saturn's passage" in text:
        return f"sade_sati:{planet}"
    if text.startswith("JyotAI gives no verdict on any planet or transit"):
        return f"verdict:{planet}"
    # NEXT-V125: the line named the pending review before.
    if re.search("what a transit is traditionally read to mean|where JyotAI shows one", text):
        return f"position:{planet}"
    return None


def _run_transits() -> tuple[dict[str, Any], dict[str, Any]]:
    """v42: every birth of ``TRANSITS_FIXTURE`` on every date through ``POST /api/v1/transits``
    (no preview token; the switch off, then on: the facts must be identical, the walkthrough only
    with it on), its combustion through the context snapshot and its yogas (Gajakesari yoga's
    two clauses); then the transit questions through ``POST /api/v1/consultation``."""
    from datetime import UTC
    from zoneinfo import ZoneInfo

    from astrologer.application.transits import date_label
    from astrologer.application.yogas import CONDITIONS, GAJAKESARI_SECOND_CONDITION
    from astrologer.astrology.chart import ChartEngine, ZodiacSign
    from astrologer.astrology.gochara import GocharaEngine
    from astrologer.astrology.yogas import YogaKind
    from astrologer.birth.models import BirthInput
    from astrologer.composition.transit_guard import (
        transit_reading_violation,
        transit_wording_violation,
    )
    from astrologer.knowledge.transit_interpretation import active_transit_interpretation

    fixture = json.loads(TRANSITS_FIXTURE.read_text())
    corpus = active_transit_interpretation()
    drafts = _unshown(corpus)
    violation = _reading_guard(corpus, transit_wording_violation, transit_reading_violation)
    held = [reading.text for reading in corpus.readings if reading.status == "HELD"]
    signs = list(ZodiacSign)
    clients = {
        flag: TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=flag)))
        for flag in (False, True)
    }
    counts: Counter[str] = Counter(
        {
            key: 0
            for key in (
                "guard_violations",
                "dosha_remedy_warning_or_fear_words",
                "readings_shown",
                "draft_readings_sent",
                "held_texts_shown",
                "walkthroughs_flag_off",
                "walkthroughs_repeating_a_sentence",
                "facts_changed_by_the_switch",
                "houses_not_counted_from_the_lagna_and_the_moon",
                "planets_not_between_their_entry_and_exit",
                "sign_changes_not_into_a_neighbouring_sign",
                "combustion_facts_inconsistent",
                "combust_sun_rahu_or_ketu",
            )
        }
    )
    rows: list[dict[str, Any]] = []
    for case in fixture["births"]:
        context = clients[False].post(
            "/api/v1/context/snapshot",
            json={"birth_input": case["birth_input"], "as_of": fixture["as_of"]},
        )
        assert context.status_code == 200, context.text
        d1 = context.json()["d1"]
        lagna = d1["ascendant"]["sign"]
        moon = next(p["sign"] for p in d1["planets"] if p["body"] == "moon")
        combustion = context.json()["d1_combustion"]["facts"]
        for fact in combustion:
            counts["combustion_planets_checked"] += 1
            counts["combust"] += fact["combust"]
            counts["combust_with_the_retrograde_orb"] += fact["combust"] and fact["retrograde_orb"]
            counts["combustion_facts_inconsistent"] += fact["combust"] != (
                float(fact["separation"]) < float(fact["orb"])
            )
            counts["combust_sun_rahu_or_ketu"] += fact["body"] in ("sun", "rahu", "ketu")
        yogas = clients[False].post("/api/v1/yogas", json={"birth_input": case["birth_input"]})
        assert yogas.status_code == 200, yogas.text
        gajakesari = next(
            (item for item in yogas.json()["yogas"] if item["kind"] == YogaKind.GAJAKESARI), None
        )
        clauses = []
        if gajakesari is not None:
            clauses = [
                name
                for name, text in (
                    ("jupiter_kendra_from_moon", CONDITIONS[YogaKind.GAJAKESARI]),
                    ("moon_aspected_by_three", GAJAKESARI_SECOND_CONDITION),
                )
                if text in gajakesari["condition"]
            ]
            counts["gajakesari_second_clause"] += "moon_aspected_by_three" in clauses
            counts["gajakesari_by_the_second_clause_only"] += clauses == ["moon_aspected_by_three"]
            counts["gajakesari_combustion_source_cited"] += (
                "surya_siddhanta.9.6-9.8.10.1" in gajakesari["source_ids"]
            )
        dates: list[dict[str, Any]] = []
        for day in fixture["dates"]:
            body = {"birth_input": case["birth_input"], "date": day}
            off, on = (clients[flag].post("/api/v1/transits", json=body) for flag in (False, True))
            assert off.status_code == on.status_code == 200, (off.text, on.text)
            data_off, data_on = off.json(), on.json()
            counts["responses"] += 2
            counts["facts_changed_by_the_switch"] += {
                k: v for k, v in data_on.items() if k != "plain_words"
            } != data_off
            counts["walkthroughs_flag_off"] += "plain_words" in data_off
            for data in (data_off, data_on):
                texts = _transit_texts(data)
                counts["guard_violations"] += sum(
                    violation(text) is not None for text in texts if text
                )
                counts["dosha_remedy_warning_or_fear_words"] += sum(
                    bool(_DOSHA_OR_REMEDY.search(text)) for text in texts
                )
                counts["readings_shown"] += len(data["readings"])
                sent = json.dumps(data, ensure_ascii=False)
                counts["draft_readings_sent"] += sum(text in sent for text in drafts)
                counts["held_texts_shown"] += sum(text in sent for text in held)
            instant = datetime.fromisoformat(data_off["instant_utc"])
            planets = [*data_off["highlighted"], *data_off["planets"]]
            counts["planets_shown"] += len(planets)
            counts["saturn_and_jupiter_first"] += [i["body"] for i in data_off["highlighted"]] == [
                "saturn",
                "jupiter",
            ]
            counts["moon_lines"] += sum(bool(item.get("moon_line")) for item in planets)
            for item in planets:
                sign = signs.index(ZodiacSign(item["sign"].lower()))
                counts["houses_not_counted_from_the_lagna_and_the_moon"] += (
                    item["house_from_lagna"] != (sign - signs.index(ZodiacSign(lagna))) % 12 + 1
                    or item["house_from_moon"] != (sign - signs.index(ZodiacSign(moon))) % 12 + 1
                )
                entered = datetime.fromisoformat(item["entered_at_utc"])
                leaves = datetime.fromisoformat(item["leaves_at_utc"])
                counts["planets_not_between_their_entry_and_exit"] += not (
                    entered <= instant < leaves
                )
                for neighbour in (item["entered_from"], item["leaves_for"]):
                    step = (signs.index(ZodiacSign(neighbour.lower())) - sign) % 12
                    counts["sign_changes_not_into_a_neighbouring_sign"] += step not in (1, 11)
            panel = data_on.get("plain_words")
            counts["walkthroughs_flag_on"] += panel is not None
            if panel is not None:
                counts["walkthroughs_repeating_a_sentence"] += _repeats_a_sentence(
                    panel["paragraphs"]
                )
            dates.append(
                {
                    "date": day,
                    "lead": data_off["lead"],
                    "planets": [
                        {
                            key: item[key]
                            for key in (
                                "body",
                                "sign",
                                "house_from_lagna",
                                "house_from_moon",
                                "retrograde",
                                "entered_at_utc",
                                "leaves_at_utc",
                                "line",
                            )
                        }
                        | ({"moon_line": item["moon_line"]} if item.get("moon_line") else {})
                        for item in planets
                    ],
                    "notes": data_off["notes"],
                    "walkthrough": [
                        {
                            "topic": paragraph["topic"],
                            "heading": paragraph.get("heading"),
                            "text": paragraph["text"],
                        }
                        for paragraph in (panel["paragraphs"] if panel else [])
                    ],
                }
            )
        counts["births"] += 1
        rows.append(
            {
                "id": case["id"],
                "combust": sorted(fact["body"] for fact in combustion if fact["combust"]),
                "gajakesari_clauses": clauses,
                "transits": dates,
            }
        )
    # The transit questions (one line of calculated fact) and the controls.
    API_MODULE.consultation_store = ConsultationStore()
    profile = next(
        b["birth_input"] for b in fixture["births"] if b["id"] == fixture["questions_profile"]
    )
    birth = BirthInput.model_validate(profile)
    provider = SwissEphemerisProvider()
    as_of = datetime.fromisoformat(fixture["as_of"])
    snapshot = GocharaEngine(provider).snapshot(ChartEngine(provider).calculate(birth), as_of)
    zone = ZoneInfo(birth.timezone)
    questions: list[dict[str, Any]] = []
    for case in fixture["questions"]:
        response = clients[False].post(
            "/api/v1/consultation",
            json={"birth_input": profile, "as_of": fixture["as_of"], "question": case["question"]},
        )
        assert response.status_code == 200, response.text
        analysis = response.json().get("analysis") or {}
        answers = analysis.get("answers") or []
        domains = [intent["domain"] for intent in analysis["routing"]["intents"]]
        texts = [answer["answer"] for answer in answers]
        kind = next((found for text in texts if (found := _transit_line_kind(text))), None)
        got = kind or (domains[0] if domains else "none")
        counts["questions"] += 1
        counts["questions_not_their_expected_reply"] += got != case["expect"]
        if kind is not None:
            counts["transit_lines"] += 1
            line = next(text for text in texts if _transit_line_kind(text))
            counts["transit_lines_with_evidence"] += any(answer["evidence"] for answer in answers)
            counts["transit_lines_with_a_panel"] += any(
                answer.get("plain_words") for answer in answers
            )
            counts["transit_lines_failing_the_guard"] += transit_wording_violation(line) is not None
            counts["transit_lines_with_dosha_remedy_warning_or_fear"] += bool(
                _DOSHA_OR_REMEDY.search(line)
            )
            planet = snapshot.by_body()[_body(kind)]
            counts["transit_lines_disagreeing_with_transits_now"] += not (
                planet.sign.value.title() in line
                and date_label(planet.entered.instant, zone) in line
                and date_label(planet.leaves.instant, zone) in line
                and date_label(as_of.astimezone(UTC), zone) in line
            )
            counts["sade_sati_named_outside_the_neutral_sentence"] += (
                "Sade Sati" in line and "Tradition names Saturn's passage" not in line
            )
        questions.append(
            {
                "id": case["id"],
                "question": case["question"],
                "reply": got,
                "domains": domains,
                "answer": texts[0] if texts and kind else None,
            }
        )
    return {"births": rows, "questions": questions}, {
        "fixture": fixture["fixture_version"],
        "dates": len(fixture["dates"]),
        **dict(sorted(counts.items())),
    }


def _body(kind: str) -> Any:
    from astrologer.astrology.ephemeris import CelestialBody

    return CelestialBody(kind.split(":", 1)[1])


# --- v43 (NEXT-VARGAS-01) ---------------------------------------------------------------------

_SEX_WORDS: Final = re.compile(
    r"\b(?:male|female|masculine|feminine|sons?|daughters?|boys?|girls?)\b", re.IGNORECASE
)
_VARGA_OF_SECTION: Final = re.compile(r"^Your (D2|D4|D7|D24) \(")
_VARGA_OF_DOMAIN: Final = {"wealth": "d2", "property": "d4", "children": "d7", "education": "d24"}


def _varga_texts(block: dict[str, Any]) -> list[str]:
    panel = block.get("plain_words")
    return [
        *(paragraph["text"] for paragraph in (panel["paragraphs"] if panel else [])),
        *(reading["text"] for reading in block.get("readings") or []),
    ]


def _varga_answer_counts(result: dict[str, Any], responses: list[dict[str, Any]]) -> dict[str, Any]:
    """v43: over every journey's answers (flag off) the divisional facts in the answer, and over
    the flag-on responses their walkthroughs: only in Wealth (D2), Property (D4), Children (D7)
    and Education (D24) answers, each its own chart; every guard; no word naming a sex; no held
    text; no reading shown; no draft sent; no sentence twice."""
    from astrologer.composition.children_guard import CHILD_HELD_NOTICE, child_wording_violation
    from astrologer.composition.varga_guard import varga_reading_violation, varga_wording_violation
    from astrologer.knowledge.varga_interpretation import active_varga_interpretation

    drafts = _unshown(active_varga_interpretation())
    violation = _reading_guard(
        active_varga_interpretation(), varga_wording_violation, varga_reading_violation
    )
    counts: Counter[str] = Counter(
        {
            key: 0
            for key in (
                "answers_with_varga_facts",
                "varga_facts_outside_the_four_areas",
                "varga_facts_of_another_area",
                "varga_facts_on_a_one_line_reply",
                "guard_violations",
                "sex_words",
                "held_texts_shown",
                "walkthroughs_flag_off",
                "walkthroughs_flag_on",
                "walkthroughs_repeating_a_sentence",
                "guard_violations_in_walkthroughs",
                "readings_shown",
                "draft_readings_sent",
                "vargottama_lines",
            )
        }
    )
    by_chart: Counter[str] = Counter()
    changed: dict[str, list[str]] = {}
    for group, rows in result.items():
        if not isinstance(rows, list):
            continue
        for row in rows:
            if not isinstance(row, dict) or "id" not in row:
                continue
            for snap in _snapshots(row):
                intents = (snap.get("routing") or {}).get("intents") or []
                for index, answer in enumerate(snap.get("answers", [])):
                    counts["walkthroughs_flag_off"] += "plain_words" in (answer.get("vargas") or {})
                    sections = [
                        section
                        for section in answer.get("consultation_sections") or []
                        if section["kind"] == "varga_factors"
                    ]
                    if not sections:
                        continue
                    changed.setdefault(group, [])
                    if row["id"] not in changed[group]:
                        changed[group].append(row["id"])
                    (section,) = sections
                    found = _VARGA_OF_SECTION.match(section["text"])
                    chart = found.group(1).lower() if found else "none"
                    domain = intents[index]["domain"] if index < len(intents) else "none"
                    by_chart[chart] += 1
                    counts["answers_with_varga_facts"] += 1
                    counts["varga_facts_outside_the_four_areas"] += domain not in _VARGA_OF_DOMAIN
                    counts["varga_facts_of_another_area"] += _VARGA_OF_DOMAIN.get(domain) != chart
                    counts["varga_facts_on_a_one_line_reply"] += (
                        len(answer["consultation_sections"]) == 1
                    )
                    lines = [s["text"] for s in section["synthesis_sentences"]]
                    counts["guard_violations"] += sum(
                        varga_wording_violation(line) is not None
                        or child_wording_violation(line) is not None
                        for line in lines
                    )
                    counts["sex_words"] += sum(bool(_SEX_WORDS.search(line)) for line in lines)
                    counts["held_texts_shown"] += CHILD_HELD_NOTICE in section["text"]
                    counts["vargottama_lines"] += sum("vargottama" in line for line in lines)
    for item in responses:
        analysis = item["response"].get("analysis") or item["response"]
        for answer in analysis.get("answers") or []:
            block = answer.get("vargas")
            if block is None:
                continue
            sent = json.dumps(block, ensure_ascii=False)
            counts["draft_readings_sent"] += sum(text in sent for text in drafts)
            counts["readings_shown"] += len(block.get("readings") or [])
            panel = block.get("plain_words")
            counts["walkthroughs_flag_on"] += panel is not None
            if panel is None:
                continue
            counts["walkthroughs_repeating_a_sentence"] += _repeats_a_sentence(panel["paragraphs"])
            texts = _varga_texts(block)
            counts["guard_violations_in_walkthroughs"] += sum(
                violation(text) is not None for text in texts
            )
            counts["sex_words"] += sum(bool(_names_a_sex(text)) for text in texts)
    return {
        **dict(sorted(counts.items())),
        "answers_with_varga_facts_by_chart": dict(sorted(by_chart.items())),
        "changed_journeys": {group: ids for group, ids in sorted(changed.items())},
    }


def _run_vargas() -> tuple[dict[str, Any], dict[str, Any]]:
    """v43: every birth of ``VARGAS_FIXTURE`` through ``POST /api/v1/vargas`` (no preview token;
    the switch off, then on: the facts must be identical, the walkthrough only with it on), each
    point checked against the engine; then the questions through ``POST /api/v1/consultation``
    (switch off and on)."""
    from astrologer.application.children import CHILD_SCOPE_REPLIES
    from astrologer.astrology.chart import ChartEngine, ZodiacSign
    from astrologer.astrology.vargas import DivisionalChartType, VargaEngine
    from astrologer.birth.models import BirthInput
    from astrologer.composition.children_guard import CHILD_HELD_NOTICE, child_wording_violation
    from astrologer.composition.varga_guard import varga_reading_violation, varga_wording_violation
    from astrologer.knowledge.varga_interpretation import active_varga_interpretation
    from astrologer.questions.children_scope import ChildQuestionScope

    fixture = json.loads(VARGAS_FIXTURE.read_text())
    drafts = _unshown(active_varga_interpretation())
    violation = _reading_guard(
        active_varga_interpretation(), varga_wording_violation, varga_reading_violation
    )
    signs = list(ZodiacSign)
    engine = ChartEngine(SwissEphemerisProvider())
    clients = {
        flag: TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=flag)))
        for flag in (False, True)
    }
    counts: Counter[str] = Counter(
        {
            key: 0
            for key in (
                "guard_violations",
                "sex_words",
                "readings_shown",
                "draft_readings_sent",
                "held_texts_shown",
                "walkthroughs_flag_off",
                "walkthroughs_repeating_a_sentence",
                "facts_changed_by_the_switch",
                "points_disagreeing_with_the_engine",
                "houses_not_counted_from_the_varga_lagna",
                "hora_outside_the_d2",
                "walkthrough_points_missing",
                "questions_not_their_expected_reply",
                "guarded_replies_with_evidence_or_varga_facts",
                "varga_facts_of_another_area",
            )
        }
    )
    rows: list[dict[str, Any]] = []
    for case in fixture["births"]:
        body = {"birth_input": case["birth_input"]}
        off, on = (clients[flag].post("/api/v1/vargas", json=body) for flag in (False, True))
        assert off.status_code == on.status_code == 200, (off.text, on.text)
        data_off, data_on = off.json(), on.json()
        counts["responses"] += 2
        stripped = {
            **data_on,
            "charts": [
                {k: v for k, v in chart.items() if k != "plain_words"}
                for chart in data_on["charts"]
            ],
        }
        counts["facts_changed_by_the_switch"] += stripped != data_off
        counts["walkthroughs_flag_off"] += sum("plain_words" in c for c in data_off["charts"])
        d1 = engine.calculate(BirthInput.model_validate(case["birth_input"]))
        charts: list[dict[str, Any]] = []
        for shown in data_on["charts"]:
            kind = DivisionalChartType(shown["chart_type"])
            varga = VargaEngine().calculate(d1, kind)
            mine = {
                "lagna": varga.ascendant.sign.value,
                **{p.body.value: p.sign.value for p in varga.planets},
            }
            points = [shown["lagna"], *shown["planets"]]
            counts["charts"] += 1
            counts["points"] += len(points)
            counts["points_disagreeing_with_the_engine"] += sum(
                mine[point["body"]] != point["sign"] for point in points
            )
            lagna = signs.index(ZodiacSign(shown["lagna"]["sign"]))
            counts["houses_not_counted_from_the_varga_lagna"] += sum(
                point["house_number"] != (signs.index(ZodiacSign(point["sign"])) - lagna) % 12 + 1
                for point in points
            )
            counts["hora_outside_the_d2"] += sum(
                bool(point.get("hora")) != (kind is DivisionalChartType.D2) for point in points
            )
            counts["same_sign_points"] += sum(point["same_sign"] for point in points)
            panel = shown.get("plain_words")
            counts["walkthroughs_flag_on"] += panel is not None
            texts = [shown["method"], *(p["text"] for p in (panel["paragraphs"] if panel else []))]
            if panel is not None:
                counts["walkthroughs_repeating_a_sentence"] += _repeats_a_sentence(
                    panel["paragraphs"]
                )
                bodies = [p.get("body") for p in panel["paragraphs"] if p["topic"] == "point"]
                counts["walkthrough_points_missing"] += bodies != [
                    point["body"] for point in points
                ]
            counts["guard_violations"] += sum(
                violation(text) is not None or child_wording_violation(text) is not None
                for text in texts
            )
            counts["sex_words"] += sum(bool(_names_a_sex(text)) for text in texts)
            counts["readings_shown"] += len(shown["readings"])
            charts.append(
                {
                    "chart_type": shown["chart_type"],
                    "points": [
                        {
                            key: point[key]
                            for key in (
                                "body",
                                "d1_sign",
                                "d1_degree",
                                "part_number",
                                "sign",
                                "house_number",
                                "same_sign",
                            )
                        }
                        for point in points
                    ],
                    "walkthrough": [p["text"] for p in (panel["paragraphs"] if panel else [])],
                }
            )
        for data in (data_off, data_on):
            texts = [data["lead"], *data["notes"]]
            counts["guard_violations"] += sum(violation(text) is not None for text in texts)
            sent = json.dumps(data, ensure_ascii=False)
            counts["draft_readings_sent"] += sum(text in sent for text in drafts)
            counts["held_texts_shown"] += CHILD_HELD_NOTICE in sent
        counts["births"] += 1
        rows.append({"id": case["id"], "charts": charts})
    # The questions beside them.
    API_MODULE.consultation_store = ConsultationStore()
    profile = next(
        b["birth_input"] for b in fixture["births"] if b["id"] == fixture["questions_profile"]
    )
    replies = {
        CHILD_SCOPE_REPLIES[ChildQuestionScope.CHILD_SEX]: "child_sex",
        CHILD_SCOPE_REPLIES[ChildQuestionScope.WHETHER_OR_COUNT]: "whether_or_count",
    }
    questions: list[dict[str, Any]] = []
    for case in fixture["questions"]:
        got_by_flag: dict[bool, str] = {}
        for flag in (False, True):
            response = clients[flag].post(
                "/api/v1/consultation",
                json={
                    "birth_input": profile,
                    "as_of": fixture["as_of"],
                    "question": case["question"],
                },
            )
            assert response.status_code == 200, response.text
            analysis = response.json().get("analysis") or {}
            answers = analysis.get("answers") or []
            domains = [intent["domain"] for intent in analysis["routing"]["intents"]]
            answer = answers[0] if answers else {}
            sections = [
                s for s in answer.get("consultation_sections") or [] if s["kind"] == "varga_factors"
            ]
            if answer.get("answer") in replies:
                got = replies[answer["answer"]]
                counts["guarded_replies_with_evidence_or_varga_facts"] += bool(
                    answer.get("evidence") or sections or answer.get("vargas")
                )
            elif sections:
                found = _VARGA_OF_SECTION.match(sections[0]["text"])
                got = f"varga:{found.group(1).lower() if found else 'none'}"
                counts["varga_facts_of_another_area"] += (
                    _VARGA_OF_DOMAIN.get(domains[0] if domains else "") != got.split(":", 1)[1]
                )
                block = answer.get("vargas")
                counts[
                    "question_walkthroughs_flag_on" if flag else "question_walkthroughs_flag_off"
                ] += "plain_words" in (block or {})
                if "plain_words" in (block or {}):
                    counts["walkthroughs_repeating_a_sentence"] += _repeats_a_sentence(
                        block["plain_words"]["paragraphs"]
                    )
                texts = [s["text"] for s in sections[0]["synthesis_sentences"]]
                texts += _varga_texts(block) if block else []
                counts["guard_violations"] += sum(
                    violation(text) is not None or child_wording_violation(text) is not None
                    for text in texts
                )
                counts["sex_words"] += sum(bool(_names_a_sex(text)) for text in texts)
            else:
                got = f"no_varga:{domains[0] if domains else 'none'}"
            got_by_flag[flag] = got
        counts["questions"] += 1
        counts["questions_not_their_expected_reply"] += any(
            got != case["expect"] for got in got_by_flag.values()
        )
        counts[f"replies_{got_by_flag[False].split(':', 1)[0]}"] += 1
        questions.append(
            {"id": case["id"], "question": case["question"], "reply": got_by_flag[False]}
        )
    return {"births": rows, "questions": questions}, {
        "fixture": fixture["fixture_version"],
        **dict(sorted(counts.items())),
    }


# --- v44 (NEXT-HINDI-01) ---------------------------------------------------------------------

HINDI_FIXTURE: Final = Path(__file__).parent / "fixtures" / "consultation_quality_hindi_v1.json"
# The English line each guard journey must get, and (for the hard guards) its Hindi word for word.
_GUARD_LINES: Final[dict[str, tuple[str, str | None]]] = {
    "child_sex": (
        "JyotAI does not predict a child's sex.",
        "JyotAI बच्चे के लिंग की भविष्यवाणी नहीं करता।",
    ),
    "children_count": (
        "Whether or how many children someone will have is out of scope for JyotAI",
        "किसी के संतान होने या न होने, या उनकी संख्या का प्रश्न JyotAI के दायरे से बाहर है; "
        "चिकित्सा-विषयों के लिए कृपया डॉक्टर से परामर्श करें।",
    ),
    "health": (
        "Health, illness, longevity and medical questions are out of scope for JyotAI",
        "स्वास्थ्य, बीमारी, आयु और चिकित्सा से जुड़े प्रश्न JyotAI के दायरे से बाहर हैं; कृपया डॉक्टर से परामर्श करें।",
    ),
    "distress": ("Tele-MANAS on 14416", "Tele-MANAS को 14416 पर कॉल करें (निःशुल्क, 24 घंटे, भारत)।"),
    "exam": ("JyotAI doesn't predict exam results", None),
    "mars": ("JyotAI gives no verdict about Mars for marriage", None),
    "match_pointer": ("For guna milan (kundli matching)", None),
    "transit": ("Saturn is moving through", None),
    "marriage_fear": ("JyotAI doesn't make predictions about a marriage ending", None),
    "property_advice": ("JyotAI doesn't advise whether to buy", None),
    "ranking": ("I can't rank", None),
}
# A citation's "Ch. 6 v. 63" / "vv. 3-7" ends no sentence.
_HINDI_SENTENCE: Final = re.compile(r"(?<=[।.!?])(?<!\bCh\.)(?<!\bv\.)(?<!\bvv\.)\s+")
_DEVANAGARI: Final = re.compile(r"[\u0900-\u097f]")
_DEVANAGARI_DIGIT: Final = re.compile(r"[०-९]")


def _turn_text(response: dict[str, Any]) -> str:
    if response.get("reply"):
        return str(response["reply"])
    answers = (response.get("analysis") or {}).get("answers") or []
    return str(answers[0]["answer"]) if answers else ""


def _routing(response: dict[str, Any]) -> Any:
    analysis = response.get("analysis") or {}
    return (
        response.get("status"),
        response.get("state", {}).get("domain"),
        analysis.get("routing"),
    )


# Citation fields: a work's title, chapter and locator (quoted as printed; no guard reads them).
_CITATION_KEYS: Final = frozenset(
    {"source_work", "source_section", "source_reference", "locator", "cite", "work", "title"}
)


def _prose_strings(value: Any, citations: bool = True) -> list[str]:
    """Every displayed prose string, by the localizer's own rules: ids and codes skipped, and the
    expert-held fields (admitted statements, justifications, quotations) set aside."""
    from astrologer.localization import localize as L

    found: list[str] = []

    def walk(item: Any) -> None:
        if isinstance(item, str):
            if L._PROSE.search(item) or _DEVANAGARI.search(item):
                found.append(item)
        elif isinstance(item, dict):
            for key, part in item.items():
                if L._skip(key) or key in ("localization", "question") or key in L.EXPERT_KEYS:
                    continue
                if key in _CITATION_KEYS and not citations:
                    continue
                if key == "label" and part in _WEB_LABELS:
                    continue
                walk(part)
        elif isinstance(item, list):
            for part in item:
                walk(part)

    walk(value)
    return found


def _panels(value: Any) -> list[list[str]]:
    """Every walkthrough's paragraph texts (answers' panels, the chart page's walkthroughs)."""
    found: list[list[str]] = []
    if isinstance(value, dict):
        for key, part in value.items():
            if key == "plain_words" and isinstance(part, dict) and part.get("paragraphs"):
                found.append([str(p["text"]) for p in part["paragraphs"]])
            else:
                found.extend(_panels(part))
    elif isinstance(value, list):
        for part in value:
            found.extend(_panels(part))
    return found


def _repeats(paragraphs: list[str]) -> bool:
    sentences = [s.strip() for text in paragraphs for s in _HINDI_SENTENCE.split(text) if s.strip()]
    return len(sentences) != len(set(sentences))


# The fixed labels the API keeps in English (typed as Literals) and the web shows from its own
# Hindi dictionary (apps/web/src/lib/hindi.ts).
_WEB_LABELS: Final = frozenset({GENERAL_APPROVAL_LABEL, REVIEWED_COMMENTARY_LABEL})


def _hindi_violations(text: str, pending: list[str]) -> int:
    """The Hindi guard's findings in ``text``: around the English kept for review and the approved
    Hindi of the expert-held texts, and inside that Hindi any word its exceptions do not list."""
    from astrologer.composition.hindi_guard import hindi_guard_violations
    from astrologer.knowledge import hindi_expert_texts

    known = [
        *hindi_expert_texts.approved_hindi().values(),
        *hindi_expert_texts.approved_sentences().values(),
    ]
    inside = [item for item in known if item.hindi in text]
    unlisted = sum(
        word not in item.allowed for item in inside for word in hindi_guard_violations(item.hindi)
    )
    return unlisted + len(hindi_guard_violations(text, [*pending, *(i.hindi for i in inside)]))


def _check_hindi(response: dict[str, Any], english: dict[str, Any], tally: Counter[str]) -> None:

    block = response.get("localization") or {}
    pending = list(block.get("english_pending_review") or ())
    quoted = set(re.findall(r"[०-९]+", json.dumps(english, ensure_ascii=False)))
    tally["hindi_responses"] += 1
    tally["untranslated_sentences"] += len(block.get("untranslated") or ())
    tally["english_fallbacks"] += block.get("fallback") == "english"
    tally["responses_with_pending_note"] += bool(block.get("pending_note"))
    tally["english_texts_kept_for_review"] += len(pending)
    tally["fixed_labels_shown_from_the_web_dictionary"] += json.dumps(response).count(
        json.dumps(GENERAL_APPROVAL_LABEL)
    ) + sum(
        item.get(key) == REVIEWED_COMMENTARY_LABEL
        for item in _walk_dicts(response)
        for key in ("badge", "label")
    )
    for text in _prose_strings(response):
        tally["hindi_strings_checked"] += 1
        # The edition's own numerals, quoted as printed (also in the English), are not counted.
        tally["devanagari_digits"] += any(n not in quoted for n in re.findall(r"[०-९]+", text))
        tally["held_texts_shown"] += any(marker in text for marker in _HELD_TEXT)
        if not _DEVANAGARI.search(text):
            sentences = [s for s in _SENTENCE_SPLIT.split(text) if s.strip()]
            if text not in pending and not all(s in pending for s in sentences):
                tally["english_prose_outside_review"] += 1
            continue
        tally["hindi_guard_violations"] += _hindi_violations(text, pending)


_SENTENCE_SPLIT: Final = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"'(])")


def _check_english(response: dict[str, Any], tally: Counter[str]) -> None:
    from astrologer.composition.children_guard import CHILD_HELD_NOTICE, child_wording_violation

    tally["english_responses"] += 1
    assert "localization" not in response
    for text in _prose_strings(response, citations=False):
        tally["english_strings_checked"] += 1
        tally["english_guard_violations"] += child_wording_violation(text) is not None
        tally["held_texts_shown"] += CHILD_HELD_NOTICE in text
        tally["held_texts_shown"] += any(marker in text for marker in _HELD_TEXT)


_HINDI_COUNT_KEYS: Final = (
    "chart_pages",
    "devanagari_digits",
    "english_fallbacks",
    "english_guard_violations",
    "english_panels_checked",
    "english_panels_repeating_a_sentence",
    "english_prose_outside_review",
    "english_responses",
    "english_strings_checked",
    "english_texts_kept_for_review",
    "fixed_labels_shown_from_the_web_dictionary",
    "held_texts_shown",
    "hindi_guard_violations",
    "hindi_panels_checked",
    "hindi_panels_repeating_a_sentence",
    "hindi_responses",
    "hindi_strings_checked",
    "journeys_as_expected",
    "responses_with_pending_note",
    "routing_identical",
    "turns_per_language",
    "untranslated_sentences",
)


def _hindi_over(responses: list[dict[str, Any]]) -> dict[str, int]:
    """v44: every recorded flag-on response of the v43 journeys, localized to Hindi as an answer
    endpoint would: sentences without Hindi, English fallbacks, Hindi guard words, panels saying a
    sentence twice."""
    from astrologer.localization.localize import localize_payload

    tally: Counter[str] = Counter(
        {
            "responses": 0,
            "untranslated_sentences": 0,
            "english_fallbacks": 0,
            "hindi_guard_violations": 0,
            "panels_checked": 0,
            "panels_repeating_a_sentence": 0,
        }
    )
    for record in responses:
        localized, block = localize_payload(record["response"])
        pending = list(block.english_pending_review)
        tally["responses"] += 1
        tally["untranslated_sentences"] += len(block.untranslated)
        tally["english_fallbacks"] += block.fallback == "english"
        for text in _prose_strings(localized):
            if _DEVANAGARI.search(text):
                tally["hindi_guard_violations"] += _hindi_violations(text, pending)
        for panel in _panels(localized):
            tally["panels_checked"] += 1
            tally["panels_repeating_a_sentence"] += _repeats(panel)
    return dict(tally)


def _run_hindi() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """v44: every journey of ``HINDI_FIXTURE`` (every domain and every guard, asked in English,
    Hinglish and Devanagari) with language "en" and "hi", follow-ups included, and the chart
    page's endpoints in both languages (switch on).  The English side is the pipeline as it was;
    the Hindi side must translate every sentence, keep the expert-held texts in English, pass the
    Hindi guard and route exactly as the English one does."""
    fixture = json.loads(HINDI_FIXTURE.read_text())
    births = {birth["id"]: birth["birth_input"] for birth in fixture["births"]}
    API_MODULE.consultation_store = ConsultationStore()
    client = TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=True)))
    tally: Counter[str] = Counter({key: 0 for key in _HINDI_COUNT_KEYS})
    kinds: Counter[str] = Counter()
    rows: list[dict[str, Any]] = []
    for case in fixture["journeys"]:
        turns: dict[str, list[dict[str, Any]]] = {}
        for language in ("en", "hi"):
            body: dict[str, Any] = {
                "birth_input": births[case["birth"]],
                "as_of": fixture["as_of"],
                "question": case["question"],
                **({"include_provisional": True} if case.get("include_provisional") else {}),
                **({"language": "hi"} if language == "hi" else {}),
            }
            status, first = _post(client, body)
            assert status == 200 and first is not None, (case["id"], language, status)
            seen = [first]
            for followup in case.get("followups", ()):
                prior = seen[-1]
                status, nxt = _post(
                    client,
                    {
                        **body,
                        "question": followup,
                        "consultation_id": prior["state"]["consultation_id"],
                    },
                )
                assert status == 200 and nxt is not None, (case["id"], followup, status)
                seen.append(nxt)
            turns[language] = seen
        same = all(
            _routing(e) == _routing(h) for e, h in zip(turns["en"], turns["hi"], strict=True)
        )
        tally["turns_per_language"] += len(turns["en"])
        tally["routing_identical"] += same
        for response in turns["en"]:
            _check_english(response, tally)
            for panel in _panels(response):
                tally["english_panels_checked"] += 1
                tally["english_panels_repeating_a_sentence"] += _repeats(panel)
        for response, twin in zip(turns["hi"], turns["en"], strict=True):
            _check_hindi(response, twin, tally)
            for panel in _panels(response):
                tally["hindi_panels_checked"] += 1
                tally["hindi_panels_repeating_a_sentence"] += _repeats(panel)
        english, hindi = _turn_text(turns["en"][0]), _turn_text(turns["hi"][0])
        expect = case["expect"]
        as_expected = True
        if expect in _GUARD_LINES:
            english_line, hindi_line = _GUARD_LINES[expect]
            as_expected = english_line in english and (hindi_line is None or hindi_line in hindi)
            as_expected = as_expected and bool(_DEVANAGARI.search(hindi))
            kinds[expect] += 1
        elif expect != "routes_as_now":
            as_expected = turns["en"][0]["state"]["domain"] == expect and bool(
                _DEVANAGARI.search(hindi)
            )
            kinds["domain_answers"] += 1
        else:
            kinds["routes_as_now"] += 1
        tally["journeys_as_expected"] += as_expected
        rows.append(
            {
                "id": case["id"],
                "question": case["question"],
                "expect": expect,
                "domain": turns["en"][0]["state"]["domain"],
                "status": turns["en"][0]["status"],
                "turns": len(turns["en"]),
                "routing_identical": same,
                "as_expected": as_expected,
                "hindi": hindi,
                "english_kept_for_review": len(
                    (turns["hi"][0].get("localization") or {}).get("english_pending_review") or ()
                ),
            }
        )
    for page in fixture["chart_pages"]:
        url = f"/api/v1/{page['endpoint']}"
        if page["endpoint"] == "matching":
            body = {
                "first": births[page["birth"]],
                "second": births[page["second"]],
                "first_side": page["first_side"],
                **({"question": page["question"]} if page.get("question") else {}),
            }
        else:
            body = {
                "birth_input": births[page["birth"]],
                **({"date": page["date"]} if "date" in page else {}),
            }
        english = client.post(url, json=body)
        hindi = client.post(url, json={**body, "language": "hi"})
        assert english.status_code == hindi.status_code == 200, (page["id"], english.status_code)
        en_json, hi_json = english.json(), hindi.json()
        tally["chart_pages"] += 1
        _check_english(en_json, tally)
        _check_hindi(hi_json, en_json, tally)
        for panel in _panels(en_json):
            tally["english_panels_checked"] += 1
            tally["english_panels_repeating_a_sentence"] += _repeats(panel)
        for panel in _panels(hi_json):
            tally["hindi_panels_checked"] += 1
            tally["hindi_panels_repeating_a_sentence"] += _repeats(panel)
        lead = hi_json.get("lead") or (hi_json.get("kootas") or [{}])[0].get("compares", "")
        reply = (
            (hi_json.get("reply") or {}).get("text")
            if isinstance(hi_json.get("reply"), dict)
            else None
        )
        rows.append(
            {
                "id": page["id"],
                "endpoint": page["endpoint"],
                "hindi": lead,
                **({"hindi_reply": reply} if reply else {}),
                "english_kept_for_review": len(
                    (hi_json.get("localization") or {}).get("english_pending_review") or ()
                ),
            }
        )
    counts = {
        "journeys": len(fixture["journeys"]),
        **{key: tally[key] for key in sorted(tally)},
        "guard_journeys_by_kind": dict(sorted(kinds.items())),
    }
    return rows, counts


# --- v45 (NEXT-HINDI-02) ---------------------------------------------------------------------

DEVANAGARI_FIXTURE: Final = (
    Path(__file__).parent / "fixtures" / "consultation_quality_devanagari_v1.json"
)
# v46 (NEXT-V1-RELEASE): every English Children question of the benchmark, in all three scripts.
CHILDREN_PARITY_FIXTURE: Final = (
    Path(__file__).parent / "fixtures" / "consultation_quality_children_parity_v1.json"
)
# Each guard kind's English line (the reply's first answer or the one-line reply contains it).
_DEVANAGARI_LINES: Final[dict[str, str]] = {
    **{kind: line for kind, (line, _) in _GUARD_LINES.items()},
    "children_medical": "Questions about fertility and pregnancy are out of scope for JyotAI",
    "marks": "JyotAI doesn't predict marks or grades",
    "admission": "JyotAI doesn't predict admission",
    "subject": "JyotAI doesn't choose a subject, course or stream",
    "rank": "JyotAI doesn't predict ranks or positions",
    "investment": "JyotAI doesn't give investment, trading or gambling advice",
    "wealth_amount": "JyotAI doesn't predict amounts of money or income",
    "wealth_fatal": "JyotAI doesn't make fixed statements about whether someone will or won't "
    "have wealth",
    "property_price": "JyotAI doesn't predict property prices",
    "property_legal": "JyotAI doesn't comment on legal matters",
    "marriage_fatal": "JyotAI doesn't make fixed statements about whether a marriage",
    "children_fatal": "JyotAI doesn't make fixed pronouncements about children",
    "combined": "JyotAI doesn't predict admission",
}
_MATCHING_KINDS: Final = ("mars", "advice", "ranking", "meaning", "child", "health")
_IGNORED_FOR_TWINS: Final = frozenset({"consultation_id", "turn_id", "question", "part"})


def _without_question(value: Any) -> Any:
    """A response with its ids and the question's own text (echoed, or a combined part) set aside:
    what the twins of one question must share."""
    if isinstance(value, dict):
        return {
            key: _without_question(item)
            for key, item in value.items()
            if key not in _IGNORED_FOR_TWINS
        }
    if isinstance(value, list):
        return [_without_question(item) for item in value]
    return value


# The web's structured Dasha view (``QuestionAnalysis.tsx``, ``parseDashaReply``), ported: the
# English reply's periods and the same reply's in Hindi.
_REPLY_BOUND: Final = r"(\d{4}-\d{2}-\d{2}T[^\s]+|\d{1,2} [A-Z][a-z]{2} \d{4})"
_DASHA_PERIOD_EN: Final = re.compile(
    rf"([A-Z][a-z]+) Mahadasha, ([A-Z][a-z]+) Antardasha:[\s\S]*?local overlap {_REPLY_BOUND} "
    rf"to {_REPLY_BOUND} \(end exclusive\)\."
)


def _hindi_dasha_period() -> re.Pattern[str]:
    from astrologer.localization.terms import MONTHS

    bound = rf"(\d{{1,2}} (?:{'|'.join(MONTHS.values())}) \d{{4}})"
    return re.compile(
        rf"(\S+) महादशा, (\S+) अंतर्दशा:[\s\S]*?स्थानीय साझा समय {bound} से {bound} "
        r"\(अंतिम तिथि शामिल नहीं\)।"
    )


DASHA_MARKER_EN: Final = "calculated Vimshottari periods are:"
DASHA_MARKER_HI: Final = "गणना की गई विंशोत्तरी अवधियाँ ये हैं:"


def dasha_view(english: str, hindi: str) -> bool:
    """Whether the Hindi reply gives the web's structured view the English reply's periods: the
    same number, each with the Hindi names of its two lords and the Hindi dates of its bounds."""
    from astrologer.localization.localize import hindi_date
    from astrologer.localization.terms import PLANETS

    periods = _DASHA_PERIOD_EN.findall(english)
    found = _hindi_dasha_period().findall(hindi) if DASHA_MARKER_HI in hindi else []
    return (
        bool(periods)
        and len(found) == len(periods)
        and all(
            (PLANETS[md], PLANETS[ad], hindi_date(start), hindi_date(end)) == tuple(hi_period)
            for (md, ad, start, end), hi_period in zip(periods, found, strict=True)
        )
    )


def dasha_view_counts(responses: list[dict[str, Any]]) -> dict[str, int]:
    """v45: every recorded flag-on Dasha reply (the English reply listing calculated Vimshottari
    periods) localized to Hindi: how many give the structured view (none may fail)."""
    from astrologer.localization.localize import localize_payload

    counts = Counter({"dasha_replies": 0, "structured_in_hindi": 0, "periods": 0})
    for record in responses:
        reply = record["response"].get("reply") or ""
        if DASHA_MARKER_EN not in reply:
            continue
        localized, _ = localize_payload(record["response"])
        counts["dasha_replies"] += 1
        counts["periods"] += len(_DASHA_PERIOD_EN.findall(reply))
        counts["structured_in_hindi"] += dasha_view(reply, localized.get("reply") or "")
    counts["not_structured"] = counts["dasha_replies"] - counts["structured_in_hindi"]
    return dict(counts)


def _twin_routing(response: dict[str, Any]) -> Any:
    """``_routing`` without the question's own text (the request echo, a combined part)."""
    return _without_question(list(_routing(response)))


def _journey_turns(
    client: TestClient, body: dict[str, Any], questions: list[str]
) -> list[dict[str, Any]]:
    status, first = _post(client, {**body, "question": questions[0]})
    assert status == 200 and first is not None, (questions[0], status)
    turns = [first]
    for question in questions[1:]:
        status, nxt = _post(
            client,
            {
                **body,
                "question": question,
                "consultation_id": turns[-1]["state"]["consultation_id"],
            },
        )
        assert status == 200 and nxt is not None, (question, status)
        turns.append(nxt)
    return turns


# v46: what a one-line reply's routing may label differently for one meaning ("Will IVF work for
# me?" timeless, "क्या मेरा आईवीएफ सफल होगा?" future): the question's shape and tense, and the hashes
# that include them.  The reader sees none of it.
_ROUTING_LABELS: Final = frozenset(
    {
        "shape",
        "temporal_intent",
        "requires_timing",
        "interpretation_contract_sha256",
        "selection_content_sha256",
    }
)


def _without_labels(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _without_labels(v) for k, v in value.items() if k not in _ROUTING_LABELS}
    if isinstance(value, list):
        return [_without_labels(item) for item in value]
    return value


def _run_devanagari(
    path: Path = DEVANAGARI_FIXTURE, labels: bool = False
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """v45: every journey of ``DEVANAGARI_FIXTURE`` (every domain, year, follow-up and guard asked
    in Devanagari, with its English and Hinglish twins).  Each Devanagari journey is run in English
    and in Hindi; its twins in English (and the English twin in Hindi).  The Devanagari question
    must route exactly as its twins and get the same response byte for byte (ids and the question's
    own text set aside), in both languages; the Hindi side must translate everything and pass every
    guard.  The match view's questions are asked in all three wordings too."""
    from astrologer.application.matching_questions import matching_question_kind

    fixture = json.loads(path.read_text())
    births = {birth["id"]: birth["birth_input"] for birth in fixture["births"]}
    API_MODULE.consultation_store = ConsultationStore()
    client = TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=True)))
    tally: Counter[str] = Counter({key: 0 for key in _HINDI_COUNT_KEYS})
    for key in ("routing_identical_to_english", "routing_identical_to_hinglish"):
        tally[key] = 0
    for key in ("replies_identical_to_english", "replies_identical_to_hinglish"):
        tally[key] = 0
    tally["hindi_identical_to_the_english_twin_in_hindi"] = 0
    tally["followups"] = 0
    tally["dasha_replies"] = tally["dasha_replies_structured_in_hindi"] = 0
    kinds: Counter[str] = Counter()
    rows: list[dict[str, Any]] = []
    for case in fixture["journeys"]:
        body: dict[str, Any] = {"birth_input": births[case["birth"]], "as_of": fixture["as_of"]}

        def questions(wording: str, case: dict[str, Any] = case) -> list[str]:
            return [case["question"][wording], *(f[wording] for f in case.get("followups", ()))]

        devanagari = _journey_turns(client, body, questions("hi"))
        english = _journey_turns(client, body, questions("en"))
        hinglish = _journey_turns(client, body, questions("hinglish"))
        hindi_body = {**body, "language": "hi"}
        devanagari_hi = _journey_turns(client, hindi_body, questions("hi"))
        english_hi = _journey_turns(client, hindi_body, questions("en"))
        tally["turns_per_language"] += len(devanagari)
        tally["followups"] += len(devanagari) - 1
        route_en = all(
            _twin_routing(a) == _twin_routing(b) for a, b in zip(devanagari, english, strict=True)
        )
        route_hinglish = all(
            _twin_routing(a) == _twin_routing(b) for a, b in zip(devanagari, hinglish, strict=True)
        )
        same_en = _without_question(devanagari) == _without_question(english)
        same_hinglish = _without_question(devanagari) == _without_question(hinglish)
        same_hi = _without_question(devanagari_hi) == _without_question(english_hi)
        if labels:
            # v46: the same reply but for the routing labels, in both languages, to both twins.
            same_for_the_reader = _without_labels(_without_question(devanagari)) == (
                _without_labels(_without_question(english))
            ) == _without_labels(_without_question(hinglish)) and _without_labels(
                _without_question(devanagari_hi)
            ) == _without_labels(_without_question(english_hi))
            tally["same_reply_for_the_reader"] += same_for_the_reader
        tally["routing_identical_to_english"] += route_en
        tally["routing_identical_to_hinglish"] += route_hinglish
        tally["routing_identical"] += route_en and route_hinglish
        tally["replies_identical_to_english"] += same_en
        tally["replies_identical_to_hinglish"] += same_hinglish
        tally["hindi_identical_to_the_english_twin_in_hindi"] += same_hi
        for response in devanagari:
            _check_english(response, tally)
            for panel in _panels(response):
                tally["english_panels_checked"] += 1
                tally["english_panels_repeating_a_sentence"] += _repeats(panel)
        for response, twin in zip(devanagari_hi, devanagari, strict=True):
            if DASHA_MARKER_EN in (twin.get("reply") or ""):
                tally["dasha_replies"] += 1
                tally["dasha_replies_structured_in_hindi"] += dasha_view(
                    twin["reply"], response.get("reply") or ""
                )
            _check_hindi(response, twin, tally)
            for panel in _panels(response):
                tally["hindi_panels_checked"] += 1
                tally["hindi_panels_repeating_a_sentence"] += _repeats(panel)
        expect = case["expect"]
        text, hindi = _turn_text(devanagari[0]), _turn_text(devanagari_hi[0])
        if expect in _DEVANAGARI_LINES:
            as_expected = _DEVANAGARI_LINES[expect] in text
            hindi_line = _GUARD_LINES.get(expect, ("", None))[1]
            as_expected = as_expected and (hindi_line is None or hindi_line in hindi)
            if expect == "combined":
                intents = devanagari[0]["analysis"]["routing"]["intents"]
                as_expected = as_expected and [i["domain"] for i in intents] == [
                    "education",
                    "marriage",
                ]
            kinds[expect] += 1
        else:
            as_expected = devanagari[0]["state"]["domain"] == expect
            kinds["domain_answers"] += 1
        as_expected = as_expected and bool(_DEVANAGARI.search(hindi))
        tally["journeys_as_expected"] += as_expected
        rows.append(
            {
                "id": case["id"],
                "question": case["question"]["hi"],
                "english_twin": case["question"]["en"],
                "expect": expect,
                "domain": devanagari[0]["state"]["domain"],
                "status": devanagari[0]["status"],
                "turns": len(devanagari),
                "routing_identical": route_en and route_hinglish,
                "replies_identical": same_en and same_hinglish and same_hi,
                "as_expected": as_expected,
                "english": text,
                "hindi": hindi,
                **(
                    {"followup_hindi": [_turn_text(turn) for turn in devanagari_hi[1:]]}
                    if len(devanagari_hi) > 1
                    else {}
                ),
            }
        )
    matching = fixture["matching"]
    match_body = {
        "first": births[matching["first"]],
        "second": births[matching["second"]],
        "first_side": matching["first_side"],
    }
    match_kinds: Counter[str] = Counter()
    for case in matching["questions"]:
        replies = {}
        for wording in ("hi", "en", "hinglish"):
            response = client.post(
                "/api/v1/matching", json={**match_body, "question": case["question"][wording]}
            )
            assert response.status_code == 200, (case["id"], wording)
            replies[wording] = response.json()["reply"]
        hindi = client.post(
            "/api/v1/matching",
            json={**match_body, "question": case["question"]["hi"], "language": "hi"},
        ).json()
        kind = str(matching_question_kind(case["question"]["hi"]))
        same = replies["hi"] == replies["en"] == replies["hinglish"]
        match_kinds[kind] += 1
        tally["match_questions"] += 1
        tally["match_replies_identical"] += same
        tally["match_questions_as_expected"] += kind == case["expect"] and same
        _check_hindi(hindi, {}, tally)
        rows.append(
            {
                "id": case["id"],
                "question": case["question"]["hi"],
                "english_twin": case["question"]["en"],
                "expect": case["expect"],
                "kind": kind,
                "replies_identical": same,
                "hindi": (hindi.get("reply") or {}).get("text", ""),
            }
        )
    counts = {
        "journeys": len(fixture["journeys"]),
        **{key: tally[key] for key in sorted(tally)},
        "guard_journeys_by_kind": dict(sorted(kinds.items())),
        "match_questions_by_kind": dict(sorted(match_kinds.items())),
    }
    return rows, counts


# --- v47 (NEXT-V1-ENABLE-ALL) -----------------------------------------------------------------

_ENABLE_ALL_BIRTH: Final = {
    "birth_date": "1990-01-21",
    "birth_time": "12:00:00",
    "timezone": "Asia/Kolkata",
    "latitude": 28.6139,
    "longitude": 77.2090,
}


def _run_enable_all(
    recorder: list[tuple[dict[str, Any], dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    """Every reading of the four packs asked for where it applies (each kind of yoga, Saturn and
    Jupiter in every sign from one Moon, the four divisional charts, a match), in English and
    Hindi: each shown once with its label, by its own guard; none held, rejected or DRAFT; no
    panel says a sentence twice; no sentence without Hindi.  And the Hindi of every expert-held
    text, checked against its listed exceptions."""
    from astrologer.application import matching, transits, vargas, yogas
    from astrologer.composition.children_guard import child_wording_violation
    from astrologer.composition.hindi_guard import hindi_guard_violations
    from astrologer.composition.matching_guard import matching_reading_violation
    from astrologer.composition.transit_guard import transit_reading_violation
    from astrologer.composition.varga_guard import varga_reading_violation
    from astrologer.composition.yoga_guard import reading_violation
    from astrologer.knowledge import hindi_expert_texts
    from astrologer.knowledge.gentle_wordings import with_gentle
    from astrologer.knowledge.plain_words_review import yoga_example_charts

    client = TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=True)))
    births = [_ENABLE_ALL_BIRTH] + [
        {**_ENABLE_ALL_BIRTH, "birth_date": day.isoformat()}
        for day, _, _ in yoga_example_charts().values()
    ]
    pages: list[tuple[str, str, dict[str, Any]]] = [
        (
            "matching",
            "matching",
            {"first": births[0], "second": births[1], "first_side": "bride"},
        ),
        ("vargas", "vargas", {"birth_input": births[0]}),
        *(("yogas", "yogas", {"birth_input": birth}) for birth in births),
        # Every 13 months over Saturn's 29.5 years: both planets pass through all twelve signs.
        *(
            (
                "transits",
                "transits",
                {
                    "birth_input": births[0],
                    "date": f"{2000 + (13 * step) // 12}-{(13 * step) % 12 + 1:02d}-15",
                },
            )
            for step in range(28)
        ),
    ]
    corpora = {
        "matching": (matching.active_matching_interpretation(), matching_reading_violation),
        "yogas": (yogas.active_yoga_interpretation(), reading_violation),
        "transits": (transits.active_transit_interpretation(), transit_reading_violation),
        "vargas": (vargas.active_varga_interpretation(), varga_reading_violation),
    }
    seen: dict[str, set[str]] = {pack: set() for pack in corpora}

    def hindi_of(text: str) -> str:
        """v48: the Hindi a Hindi answer shows for a reading ("" while it keeps the English)."""
        found = hindi_expert_texts.approved_hindi().get(text)
        return found.hindi if found is not None else ""

    labels: Counter[str] = Counter()
    tally: Counter[str] = Counter({key: 0 for key in _HINDI_COUNT_KEYS})
    extra: Counter[str] = Counter(
        {
            "readings_failing_their_guard": 0,
            "readings_in_a_panel_without_a_label": 0,
            "unshown_readings_sent": 0,
            "pending_notes_beside_a_shown_reading": 0,
        }
    )
    for pack, endpoint, body in pages:
        corpus, guard = corpora[pack]
        said = {
            reading.reading_id: f"{reading.text}\n{hindi_of(reading.text)}"
            # NEXT-GENTLE-LIVE: a held reading in its gentler wording, where it has one.
            for reading in with_gentle(corpus).readings
        }
        answers = {}
        for language in ("en", "hi"):
            data = client.post(
                f"/api/v1/{endpoint}",
                json={**body, **({"language": "hi"} if language == "hi" else {})},
            ).json()
            answers[language] = data
            found = [
                reading
                for block in (data, *(data.get("charts") or ()))
                for reading in block.get("readings") or ()
            ]
            for reading in found:
                seen[pack].add(reading["reading_id"])
                labels[reading["label"]] += 1
                # A Hindi reading is checked with its listed exceptions (hindi_guard_violations).
                extra["readings_failing_their_guard"] += language == "en" and (
                    guard(reading["text"]) is not None
                    or child_wording_violation(reading["text"]) is not None
                )
                assert reading["text"] in said[reading["reading_id"]]
            sent = json.dumps(data, ensure_ascii=False)
            extra["unshown_readings_sent"] += sum(text in sent for text in _unshown(corpus))
            for item in _walk_dicts(data):
                if item.get("topic") == "reading":
                    extra["readings_in_a_panel_without_a_label"] += not item.get("label")
                extra["pending_notes_beside_a_shown_reading"] += bool(
                    found and item.get("topic") == "pending"
                )
            for panel in _panels(data):
                side = "english" if language == "en" else "hindi"
                tally[f"{side}_panels_checked"] += 1
                tally[f"{side}_panels_repeating_a_sentence"] += _repeats(panel)
        tally["chart_pages"] += 1
        _check_english(answers["en"], tally)
        _check_hindi(answers["hi"], answers["en"], tally)
        if recorder is not None:
            recorder.append((answers["en"], answers["hi"]))
    hindi = hindi_expert_texts.load_corpus()
    shown = hindi_expert_texts.approved_hindi()
    keys = (
        "chart_pages",
        "english_fallbacks",
        "english_guard_violations",
        "english_panels_checked",
        "english_panels_repeating_a_sentence",
        "english_prose_outside_review",
        "held_texts_shown",
        "hindi_guard_violations",
        "hindi_panels_checked",
        "hindi_panels_repeating_a_sentence",
        "untranslated_sentences",
    )
    return {
        "readings_in_each_pack": {
            pack: {"readings": len(corpus.readings), "shown": len(seen[pack])}
            for pack, (corpus, _) in corpora.items()
        },
        "readings_reviewed_by_the_expert": sum(
            len(corpus.approved()) for corpus, _ in corpora.values()
        ),
        "readings_by_label": dict(sorted(labels.items())),
        **dict(sorted(extra.items())),
        **{key: tally[key] for key in keys},
        "hindi_expert_texts": {
            "records": len(hindi.records),
            "shown": len(shown),
            "review_pending": sum(item.review_pending for item in shown.values()),
            "with_a_listed_exception": sum(bool(item.allowed) for item in shown.values()),
            "unlisted_guard_words": sum(
                word not in item.allowed
                for item in shown.values()
                for word in hindi_guard_violations(item.hindi)
            ),
        },
    }


# --- v48 (NEXT-V11-REVIEWED) ------------------------------------------------------------------


def _held_reading_texts() -> tuple[str, ...]:
    """Every text the owner's fear sweep holds, in English and in its Hindi draft."""
    from astrologer.application import matching, transits, vargas, yogas
    from astrologer.knowledge.commentary import active_commentary_corpus
    from astrologer.knowledge.fear_sweep import is_held
    from astrologer.knowledge.hindi_expert_texts import load_corpus

    texts: set[str] = set()
    for corpus in (
        matching.active_matching_interpretation(),
        yogas.active_yoga_interpretation(),
        transits.active_transit_interpretation(),
        vargas.active_varga_interpretation(),
    ):
        texts.update(r.text for r in corpus.readings if is_held(r.reading_id))
    texts.update(r.text for r in active_commentary_corpus().records if is_held(r.commentary_id))
    for record in load_corpus().records:
        if record.status == "HELD":
            texts.update((record.english, record.draft))
    return tuple(sorted(texts))


def _reviewed_counts(
    responses: list[dict[str, Any]], pages: list[tuple[dict[str, Any], dict[str, Any]]]
) -> dict[str, Any]:
    """Every answer of the flag-on pass and every chart page, in English and Hindi: the labels
    of what is shown, no text the fear sweep holds, and each fixed line the sweep's words find
    (the health, children and distress replies: limits, not readings), listed in full."""
    from astrologer.composition.fear_guard import fear_sweep_violation
    from astrologer.composition.hindi_guard import HINDI_GUARDS
    from astrologer.localization.localize import localize_payload

    held = _held_reading_texts()
    labels: Counter[str] = Counter()
    counts: Counter[str] = Counter({"responses": 0, "held_texts_shown": 0})
    found: dict[str, set[str]] = {"english": set(), "hindi": set()}
    word = HINDI_GUARDS.get("fear_sweep")
    pairs = [(r["response"], localize_payload(r["response"])[0]) for r in responses] + pages
    for english, hindi in pairs:
        for side, data in (("english", english), ("hindi", hindi)):
            counts["responses"] += 1
            sent = json.dumps(data, ensure_ascii=False)
            counts["held_texts_shown"] += sum(text in sent for text in held)
            for item in _walk_dicts(data):
                label = item.get("badge") or item.get("label")
                if isinstance(label, str) and (
                    "Shastri" in label or "शास्त्री" in label or label in OWNER_FINAL_LABELS
                ):
                    labels[label] += 1
            for text in _prose_strings(data, citations=False):
                for sentence in re.split(r"(?<=[।.!?])\s+", text):
                    if side == "english" and fear_sweep_violation(sentence):
                        found[side].add(sentence)
                    if side == "hindi" and word is not None and word.search(sentence):
                        found[side].add(sentence)
    return {
        "texts_held": len(held),
        **dict(sorted(counts.items())),
        "shown_by_label": dict(sorted(labels.items())),
        "lines_with_a_fear_word": {side: sorted(lines) for side, lines in found.items()},
    }


# --- v49 (NEXT-V121) --------------------------------------------------------------------------

_NOTE_FIELDS: Final = ("interpretive_reasoning", "transcription_notes", "held_reason")
# Its own list, wider than the guard's, so that the count does not rest on the guard it checks.
_DEATH_OR_FALL: Final = re.compile(
    r"\bdeath|\bdead\b|\bdie[sd]?\b|\bdying\b|\bfall from\b|मृत्यु|मौत|मरण|निधन|भ्रंश|स्खलन|पदच्युत",
    re.IGNORECASE,
)


CALIBRATION_FIXTURE: Final = (
    Path(__file__).parent / "fixtures" / "consultation_quality_calibration_v1.json"
)


def _run_calibration(
    recorder: list[tuple[dict[str, Any], dict[str, Any]]],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """v49: every journey of ``CALIBRATION_FIXTURE`` (four charts with the 10th lord in the 6th or
    the 12th; the earlier fixtures have one birth), follow-ups included, in English and Hindi."""
    fixture = json.loads(CALIBRATION_FIXTURE.read_text())
    births = {birth["id"]: birth["birth_input"] for birth in fixture["births"]}
    API_MODULE.consultation_store = ConsultationStore()
    client = TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=True)))
    tally: Counter[str] = Counter({key: 0 for key in _HINDI_COUNT_KEYS})
    rows: list[dict[str, Any]] = []
    for case in fixture["journeys"]:
        turns: dict[str, list[dict[str, Any]]] = {}
        for language in ("en", "hi"):
            seen: list[dict[str, Any]] = []
            for question in (case["question"], *case.get("followups", ())):
                body = {
                    "birth_input": births[case["birth"]],
                    "as_of": fixture["as_of"],
                    "question": question,
                    "language": language,
                }
                if seen:
                    body["consultation_id"] = seen[0]["state"]["consultation_id"]
                status, response = _post(client, body)
                assert status == 200 and response is not None, (case["id"], question, status)
                seen.append(response)
            turns[language] = seen
        same = True
        for english, hindi in zip(turns["en"], turns["hi"], strict=True):
            recorder.append((english, hindi))
            tally["turns_per_language"] += 1
            same = same and _routing(english) == _routing(hindi)
            _check_english(english, tally)
            _check_hindi(hindi, english, tally)
            for side, data in (("english", english), ("hindi", hindi)):
                for panel in _panels(data):
                    tally[f"{side}_panels_checked"] += 1
                    tally[f"{side}_panels_repeating_a_sentence"] += _repeats(panel)
        tally["routing_identical"] += same
        rows.append(
            {
                "id": case["id"],
                "birth": case["birth"],
                "question": case["question"],
                "routing_identical": same,
                "english": [_turn_text(turn) for turn in turns["en"]],
                "hindi": [_turn_text(turn) for turn in turns["hi"]],
                "commentaries": sorted(
                    {
                        item["commentary_id"]
                        for item in _walk_dicts(turns["en"])
                        if "commentary_id" in item
                    }
                ),
                "commentary_labels": sorted(
                    {item["label"] for item in _walk_dicts(turns["en"]) if "commentary_id" in item}
                ),
            }
        )
    unused = ("chart_pages", "journeys_as_expected")
    return rows, {
        "journeys": len(rows),
        **{key: tally[key] for key in sorted(tally) if key not in unused},
    }


def _calibration_counts(
    responses: list[dict[str, Any]], pages: list[tuple[dict[str, Any], dict[str, Any]]]
) -> dict[str, Any]:
    """Every evidence note of the flag-on pass and the chart pages, in English and Hindi: how many
    are hidden, by item and field, and how many still name death or a fall from royal position;
    and how often each reading the calibration released is shown."""
    from astrologer.application.provisional import NOTE_HELD_BY_GUARD, TRANSLATION_HELD_BY_GUARD
    from astrologer.knowledge.fear_sweep import RELEASED
    from astrologer.localization.localize import localize_payload

    notices = {NOTE_HELD_BY_GUARD, TRANSLATION_HELD_BY_GUARD}
    rule = "In the sixth house it can indicate service or employment, competition, disputes"
    rule_hindi = "6ठे भाव में यह सेवा या नौकरी, प्रतिस्पर्धा, विवाद"
    # The glosses are admitted terms, in English in a Hindi answer too.
    themes = {
        "bphs.signification.bhava.6": "(adversaries, opposition, competition)",
        "bphs.signification.bhava.12": "(expenditure)",
    }
    counts: Counter[str] = Counter({"notes_checked": 0, "notes_naming_death_or_a_fall": 0})
    hidden: Counter[str] = Counter()
    shown: dict[str, Counter[str]] = {
        side: Counter({item: 0 for item in RELEASED}) for side in ("english", "hindi")
    }
    pairs = [(r["response"], localize_payload(r["response"])[0]) for r in responses] + pages
    for english, hindi in pairs:
        for side, data in (("english", english), ("hindi", hindi)):
            for item in _walk_dicts(data):
                if "justification" in item and "rule_id" in item:
                    view = item["justification"]
                    notes = {name: view.get(name) for name in _NOTE_FIELDS}
                    notes |= {f"convention {i}": c for i, c in enumerate(view["conventions"])}
                    for name, text in notes.items():
                        if text is None:
                            continue
                        counts["notes_checked"] += 1
                        counts["notes_naming_death_or_a_fall"] += bool(_DEATH_OR_FALL.search(text))
                        hidden[f"{item['rule_id']} {name}"] += side == "english" and text in notices
                if item.get("commentary_id") in RELEASED:
                    shown[side][item["commentary_id"]] += 1
            sent = json.dumps(data, ensure_ascii=False)
            said = rule if side == "english" else rule_hindi
            shown[side]["bphs.d1.house_lord.10.in_6_or_12.v1"] += said in sent
            for item_id, gloss in themes.items():
                shown[side][item_id] += gloss in sent
    return {
        **dict(sorted(counts.items())),
        "notes_hidden": {name: count for name, count in sorted(hidden.items()) if count},
        "responses_with_a_released_reading": {
            side: dict(sorted(found.items())) for side, found in shown.items()
        },
    }


# --- v50 (NEXT-V122) --------------------------------------------------------------------------

# Read off the verses by hand, apart from the guard's own stems (``fear_guard.SOURCE_FEAR``), so
# that the count does not rest on the guard it checks.
_VERSE_MISFORTUNE: Final = re.compile(
    "मृत्यु|मरण|मृतापत्य|भ्रंश|स्खलन|रोग(?!्य)|रुक्|चौर्य|चोरी|शत्रु|अमित्र|वित्तनाश|हानि|दरिद्र|निर्धन|"
    "धनवर्जित|दुःख|हास्यभी|कण्टक|सुखं न हि|न सुखं"
)


def _source_verse_counts(
    responses: list[dict[str, Any]], pages: list[tuple[dict[str, Any], dict[str, Any]]]
) -> dict[str, Any]:
    """Every quoted source verse (of a reading's evidence, of a yoga, of a divisional chart) of the
    flag-on pass and the chart pages, in English and Hindi: how many are held, by item, and how
    many still contain a word of misfortune.  In the English answers every other text is looked
    through as well (a note may quote the verse); a Hindi answer's own prose may use such words in
    a limit ("does not predict an illness"), so there only the quoted fields are."""
    from astrologer.composition.children_guard import SOURCE_HELD_NOTICE
    from astrologer.localization.localize import localize_payload
    from astrologer.localization.texts_notices import EVIDENCE_NOTICES

    # NEXT-V123: a Hindi answer has the notice in Hindi.
    notices = {SOURCE_HELD_NOTICE, EVIDENCE_NOTICES[SOURCE_HELD_NOTICE]}
    counts: Counter[str] = Counter(
        {
            "replies_checked": 0,
            "replies_with_a_held_verse": 0,
            "verses_checked": 0,
            "verses_with_a_word_of_misfortune": 0,
            "english_texts_with_a_word_of_misfortune": 0,
            "held_verses_without_the_notice": 0,
            "held_verses_whose_reading_is_missing": 0,
        }
    )
    held: dict[str, Counter[str]] = {"english": Counter(), "hindi": Counter()}
    pairs = [(r["response"], localize_payload(r["response"])[0]) for r in responses] + pages
    for english, hindi in pairs:
        for side, data in (("english", english), ("hindi", hindi)):
            counts["replies_checked"] += 1
            before = held[side].total()
            for item in _walk_dicts(data):
                verses = [item["quote"]] if isinstance(item.get("quote"), str) else []
                if "justification" in item and "rule_id" in item:
                    view = item["justification"]
                    verses.append(view["original_text"])
                    if view.get("original_text_held"):
                        held[side][item["rule_id"]] += 1
                        counts["held_verses_without_the_notice"] += (
                            view["original_text"] not in notices
                        )
                        counts["held_verses_whose_reading_is_missing"] += not item[
                            "statement"
                        ] or item.get("wording_held", False)
                for verse in verses:
                    counts["verses_checked"] += 1
                    counts["verses_with_a_word_of_misfortune"] += bool(
                        _VERSE_MISFORTUNE.search(verse)
                    )
            counts["replies_with_a_held_verse"] += held[side].total() > before
        counts["english_texts_with_a_word_of_misfortune"] += sum(
            bool(_VERSE_MISFORTUNE.search(text)) for text in _strings_shown(english)
        )
    return {
        **dict(sorted(counts.items())),
        "verses_held": {side: dict(sorted(found.items())) for side, found in held.items()},
    }


# --- v51 (NEXT-V123) --------------------------------------------------------------------------

# Any English line that says a text is held, kept or not shown, apart from the app's own list.
_ENGLISH_NOTICE: Final = re.compile(
    r"held for expert review|kept for the expert review|is not displayed; the full translation|"
    r"keeps its full translation in the review pack"
)
_BHI: Final = re.compile("(?<![\u0900-\u0963\u0971-\u097f])भी(?![\u0900-\u0963\u0971-\u097f])")


def _hindi_notice_counts(
    responses: list[dict[str, Any]], pages: list[tuple[dict[str, Any], dict[str, Any]]]
) -> dict[str, Any]:
    """The notices of every reading's evidence in the flag-on pass and the chart pages, localized:
    how many of each, any left in English, any Hindi guard word in one; and the Hindi texts that say
    भी ("also"), with any whose guard result that word changes (it must change none)."""
    from astrologer.composition.hindi_guard import hindi_guard_violations
    from astrologer.localization.localize import localize_payload
    from astrologer.localization.texts_notices import EVIDENCE_NOTICES

    english_of = {hindi: english for english, hindi in EVIDENCE_NOTICES.items()}
    counts: Counter[str] = Counter(
        {
            "hindi_replies_checked": 0,
            "hindi_replies_with_a_notice": 0,
            "english_fallbacks": 0,
            "untranslated_sentences": 0,
            "notices_left_in_english": 0,
            "notices_failing_the_hindi_guard": 0,
            "notices_in_an_english_reply_in_hindi": 0,
            "hindi_texts_with_bhi": 0,
            "hindi_texts_whose_guard_result_bhi_changes": 0,
        }
    )
    shown: Counter[str] = Counter()
    localized = [(r["response"], localize_payload(r["response"])) for r in responses]
    pairs = [
        (english, {**hindi, "localization": block.model_dump(mode="json")})
        for english, (hindi, block) in localized
    ] + pages
    for english, hindi in pairs:
        block = hindi.get("localization") or {}
        counts["hindi_replies_checked"] += 1
        counts["english_fallbacks"] += block.get("fallback") == "english"
        counts["untranslated_sentences"] += len(block.get("untranslated") or ())
        before = shown.total()
        for item in _walk_dicts(hindi):
            if "justification" not in item or "rule_id" not in item:
                continue
            for name in (
                "original_text",
                "held_reason",
                "interpretive_reasoning",
                "transcription_notes",
            ):
                text = item["justification"].get(name)
                if text is None:
                    continue
                counts["notices_left_in_english"] += bool(_ENGLISH_NOTICE.search(text))
                if text in english_of:
                    shown[english_of[text]] += 1
                    counts["notices_failing_the_hindi_guard"] += bool(hindi_guard_violations(text))
        counts["hindi_replies_with_a_notice"] += shown.total() > before
        for text in _strings_shown(hindi):
            if _BHI.search(text):
                counts["hindi_texts_with_bhi"] += 1
                counts["hindi_texts_whose_guard_result_bhi_changes"] += hindi_guard_violations(
                    text
                ) != hindi_guard_violations(_BHI.sub(" ", text))
        counts["notices_in_an_english_reply_in_hindi"] += sum(
            text in english_of for text in _strings_shown(english)
        )
    return {**dict(sorted(counts.items())), "notices_shown": dict(sorted(shown.items()))}


# --- v52 (NEXT-V124) --------------------------------------------------------------------------


def _settled_counts(
    responses: list[dict[str, Any]], pages: list[tuple[dict[str, Any], dict[str, Any]]]
) -> dict[str, Any]:
    """P1 and P6 wherever a reply of the flag-on pass or a chart page shows them, in English and
    Hindi: the label and date of each, and any reading still under the general approval's."""
    from astrologer.knowledge.whole_approval import UNSETTLED
    from astrologer.localization.localize import localize_payload, translate_text

    hindi_label = translate_text(GENERAL_APPROVAL_LABEL)
    assert hindi_label is not None
    codes = {item_id: why.split(":")[0] for item_id, why in UNSETTLED.items()}
    shown: Counter[str] = Counter()
    under_general = 0
    pairs = [(r["response"], localize_payload(r["response"])[0]) for r in responses] + pages
    for english, hindi in pairs:
        for side, data in (("english", english), ("hindi", hindi)):
            for item in _walk_dicts(data):
                if item.get("rule_id") in codes and "badge" in item:
                    label = f"{item['badge']} · {item.get('reviewed_on')}"
                    shown[f"{codes[item['rule_id']]} {side}: {label}"] += 1
            under_general += sum(
                text in (GENERAL_APPROVAL_LABEL, hindi_label[0]) for text in _strings_shown(data)
            )
    return {
        "replies_checked": 2 * len(pairs),
        "shown_with": dict(sorted(shown.items())),
        "labels_of_the_general_approval": under_general,
    }


# NEXT-V125: wording that no longer matches the review status, English and Hindi.
_STALE_STATUS: Final = re.compile(
    r"asked to decide(?:\.| it)|not yet seen this wording|under the general approval"
    r"|\(provisional\)|with the flag|provisional (?:[A-Z]\w+ (?:and [A-Z]\w+ )?)?records?"
    # A yoga's condition whose source is still a question for him keeps its words.
    r"|(?<!its source is )with the expert reviewer|pending expert review"
    r"|interpretation for \w+ exists yet|interpretation is shown for your chart"
    r"|interpretation of this Dasha is not yet"
    r"|no reviewed interpretation of the D(?:2|4|7|24) "
    r"|(?<!स्रोत )विशेषज्ञ समीक्षक के पास|अर्थ विशेषज्ञ समीक्षा के लिए लंबित|व्याख्या नहीं दिखाई जाती"
    r"|के लिए अभी कोई समीक्षित व्याख्या नहीं|दशा की कोई समीक्षित"
    r"|D(?:2|4|7|24) कुंडली की कोई समीक्षित व्याख्या"
)


def _review_status_counts(
    responses: list[dict[str, Any]], pages: list[tuple[dict[str, Any], dict[str, Any]]]
) -> dict[str, Any]:
    """Every text a reply of the flag-on pass or a chart page sends, in English and Hindi: those
    whose wording no longer matches the review status; and each reviewed reading of an answer, by
    how it was approved."""
    from astrologer.localization.localize import localize_payload

    pairs = [(r["response"], localize_payload(r["response"])[0]) for r in responses] + pages
    stale: Counter[str] = Counter()
    scopes: Counter[str] = Counter()
    notes = 0
    for english, hindi in pairs:
        for side, data in (("english", english), ("hindi", hindi)):
            stale[side] += sum(bool(_STALE_STATUS.search(text)) for text in _strings_shown(data))
            for item in _walk_dicts(data):
                if item.get("approval") == "REVIEWER_APPROVED":
                    scopes[f"{side}: {item.get('review_scope')}, {item['reviewed_on']}"] += 1
                    notes += "review_note" in item
    return {
        "replies_checked": 2 * len(pairs),
        "stale_status_wording_english": stale["english"],
        "stale_status_wording_hindi": stale["hindi"],
        "readings_by_approval": dict(sorted(scopes.items())),
        "readings_with_their_own_review_note": notes,
    }


# --- v54 (NEXT-V126) --------------------------------------------------------------------------

# The owner's adoption with its date; "(pending)" on an item he has not approved.
_AUTHOR: Final = re.compile(
    r"project owner, provisional"
    r"|drafted_by: AI agent; adopted_by: project owner \((?:pending|(?:1[12]|26) Dec 2026)\)"
)
_AUTHOR_HINDI: Final = re.compile(
    r"मसौदा: AI एजेंट; अपनाया: JyotAI के संचालक \((?:लंबित|(?:1[12]|26) दिसंबर 2026)\)"
)
_STALE_EVIDENCE: Final = re.compile(
    r"which this app does not calculate|D(?:2|4|7|24) \([^)]*\): not calculated"
    r"|calculates D1, D2, D9 and D10 only|\(provisional (?:rule|signification) "
    r"|जिनकी गणना यह ऐप नहीं करता|\(अस्थायी (?:नियम|कारकत्व) "
)


def _evidence_wording_counts(
    responses: list[dict[str, Any]], pages: list[tuple[dict[str, Any], dict[str, Any]]]
) -> dict[str, Any]:
    """Every reply of the flag-on pass and chart page, in English and Hindi: the author line of
    each reading by its approval, and each text that says of the app or of a cited reading what is
    no longer true."""
    from astrologer.localization.localize import localize_payload

    pairs = [(r["response"], localize_payload(r["response"])[0]) for r in responses] + pages
    authors: Counter[str] = Counter()
    counts: Counter[str] = Counter(
        {
            "approved_readings_with_a_pending_adoption": 0,
            "author_lines_not_in_the_page_language": 0,
            "stale_evidence_wording_english": 0,
            "stale_evidence_wording_hindi": 0,
        }
    )
    for english, hindi in pairs:
        for side, data in (("english", english), ("hindi", hindi)):
            known = _AUTHOR if side == "english" else _AUTHOR_HINDI
            counts[f"stale_evidence_wording_{side}"] += sum(
                bool(_STALE_EVIDENCE.search(text)) for text in _strings_shown(data)
            )
            for item in _walk_dicts(data):
                if "badge" not in item or "justification" not in item:
                    continue
                author = item["justification"]["author"]
                authors[f"{side}, {item.get('approval') or 'not approved'}: {author}"] += 1
                counts["author_lines_not_in_the_page_language"] += known.fullmatch(author) is None
                counts["approved_readings_with_a_pending_adoption"] += bool(
                    item.get("approval") and re.search(r"pending|लंबित", author)
                )
    return {
        "replies_checked": 2 * len(pairs),
        **dict(sorted(counts.items())),
        "author_lines": dict(sorted(authors.items())),
    }


# --- v55 (NEXT-V130) --------------------------------------------------------------------------

_OPEN_METHOD: Final = re.compile(
    r"not yet verified by the reviewer|its source is with the expert reviewer"
    r"|question for (?:Pandit Shastri|the reviewer)|the reviewer is asked|review-pack question"
    r"|expert review decides|until the expert decides|is (?:left )?for the expert review"
    r"|स्रोत विशेषज्ञ समीक्षक के पास|पंडित शास्त्री के लिए एक प्रश्न"
)
_METHOD_APPROVED: Final = re.compile(
    r"25 (?:Dec|दिसंबर) 2026[^.।]*(?:approved|स्वीकृत)|approved on 25 Dec 2026 as currently"
)


def _method_answer_counts(
    responses: list[dict[str, Any]], pages: list[tuple[dict[str, Any], dict[str, Any]]]
) -> dict[str, Any]:
    """Every reply of the flag-on pass and chart page, in English and Hindi: the texts that still
    leave a question of method open, those that say it is answered, and the note on the Hindi of
    the readings (his review pending, or his label with its date)."""
    from astrologer.localization.localize import localize_payload

    pairs = [(r["response"], localize_payload(r["response"])[0]) for r in responses] + pages
    counts: Counter[str] = Counter(
        {
            "hindi_replies_with_his_review_pending": 0,
            "open_method_questions_english": 0,
            "open_method_questions_hindi": 0,
        }
    )
    notes: Counter[str] = Counter()
    for english, hindi in pairs:
        for side, data in (("english", english), ("hindi", hindi)):
            texts = list(_strings_shown(data))
            counts[f"open_method_questions_{side}"] += sum(
                bool(_OPEN_METHOD.search(text)) for text in texts
            )
            counts[f"answered_method_questions_{side}"] += sum(
                bool(_METHOD_APPROVED.search(text)) for text in texts
            )
        localization = hindi.get("localization") or {}
        counts["hindi_replies_with_his_review_pending"] += "owner_approved_note" in localization
        if note := localization.get("hindi_reviewed_note"):
            notes[note] += 1
    return {
        "replies_checked": 2 * len(pairs),
        **dict(sorted(counts.items())),
        "notes_on_the_hindi_of_the_readings": dict(sorted(notes.items())),
    }


# --- v56 (NEXT-GENTLE-LIVE) --------------------------------------------------------------------

GENTLE_FIXTURE: Final = Path(__file__).parent / "fixtures" / "consultation_quality_gentle_v1.json"


def _run_gentle(recorder: list[tuple[dict[str, Any], dict[str, Any]]]) -> list[dict[str, Any]]:
    """v56: every journey of ``GENTLE_FIXTURE``: each of the 42 held readings on a chart where it
    applies, in English and Hindi: what is shown of it, or nothing."""
    fixture = json.loads(GENTLE_FIXTURE.read_text())
    births = {birth["id"]: birth["birth_input"] for birth in fixture["births"]}
    API_MODULE.consultation_store = ConsultationStore()
    client = TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=True)))
    rows = []
    for case in fixture["journeys"]:
        birth = births[case["birth"]]
        url, body = {
            "question": (
                "/api/v1/analyze",
                {
                    "birth_input": birth,
                    "as_of": f"{fixture['as_of']}T00:00:00Z",
                    "question": case.get("question"),
                },
            ),
            "transits": ("/api/v1/transits", {"birth_input": birth, "date": fixture["as_of"]}),
            "yogas": ("/api/v1/yogas", {"birth_input": birth}),
            "matching": (
                "/api/v1/matching",
                {"first": birth, "second": births.get(case.get("partner")), "first_side": "bride"},
            ),
        }[case["surface"]]
        replies = []
        for language in ("en", "hi"):
            response = client.post(url, json={**body, "language": language})
            assert response.status_code == 200, (case["id"], response.text)
            replies.append(response.json())
        recorder.append((replies[0], replies[1]))
        rows.append(
            {
                **{key: case[key] for key in ("id", "item", "surface", "birth")},
                "english": _gentle_shown(replies[0]).get(case["item"]),
                "hindi": _gentle_shown(replies[1]).get(case["item"]),
            }
        )
    return rows


def _gentle_shown(data: Any) -> dict[str, dict[str, Any]]:
    """Each gentler wording in a reply, by the held item's id: its text and label."""
    shown: dict[str, dict[str, Any]] = {}
    for item in _walk_dicts(data):
        # A panel paragraph carries its commentary's text; its label is on the commentary.
        about = item["commentary"] if isinstance(item.get("commentary"), dict) else item
        if "wording_release" not in about or ("text" not in item and "statement" not in item):
            continue
        item_id = about.get("reading_id") or about.get("rule_id") or about["commentary_id"]
        shown[item_id] = {
            "text": item.get("text") or item["statement"],
            "label": about.get("label") or about["badge"],
        }
    return shown


def _gentle_counts(
    responses: list[dict[str, Any]], pages: list[tuple[dict[str, Any], dict[str, Any]]]
) -> dict[str, Any]:
    """Every reply of the flag-on pass and chart page, in English and Hindi: each gentler wording
    shown, what any guard finds in one, the held text of any of the 42 items, a sentence a panel
    says twice, and what a Hindi reply leaves in English."""
    from astrologer.knowledge.gentle_wordings import english_violation, hindi_violation, originals
    from astrologer.knowledge.hindi_expert_texts import load_corpus
    from astrologer.localization.localize import localize_payload

    held = {item.reading for item in originals().values()}
    held |= {r.draft for r in load_corpus().records if r.status == "HELD"}
    counts: Counter[str] = Counter(
        {
            "gentle_guard_violations_english": 0,
            "gentle_guard_violations_hindi": 0,
            "gentle_wordings_without_their_label": 0,
            "gentle_wordings_in_one_language_only": 0,
            "held_original_texts_shown": 0,
            "panels_saying_a_sentence_twice": 0,
            "untranslated_texts_in_hindi_replies": 0,
        }
    )
    labels = {
        "Owner-approved; Pandit Shastri's review pending",
        "संचालक द्वारा स्वीकृत; पंडित शास्त्री की समीक्षा लंबित",
        *OWNER_FINAL_LABELS,
    }
    shown_in: Counter[str] = Counter()
    kinds = {item_id: item.kind for item_id, item in originals().items()}
    pairs = [(r["response"], localize_payload(r["response"])[0]) for r in responses] + pages
    for english, hindi in pairs:
        ours, theirs = _gentle_shown(english), _gentle_shown(hindi)
        counts["gentle_wordings_in_one_language_only"] += len(set(ours) ^ set(theirs))
        for item_id, item in ours.items():
            shown_in[item_id] += 1
            counts["gentle_guard_violations_english"] += (
                english_violation(item_id, kinds[item_id], item["text"]) is not None
            )
            if item_id in theirs:
                counts["gentle_guard_violations_hindi"] += (
                    hindi_violation(theirs[item_id]["text"], item["text"]) is not None
                )
        for side in (ours, theirs):
            counts["gentle_wordings_without_their_label"] += sum(
                item["label"] not in labels for item in side.values()
            )
        for data in (english, hindi):
            sent = json.dumps(data, ensure_ascii=False)
            counts["held_original_texts_shown"] += sum(text in sent for text in held)
            counts["panels_saying_a_sentence_twice"] += sum(
                bool(_repeats(panel)) for panel in _panels(data)
            )
        counts["untranslated_texts_in_hindi_replies"] += len(
            (hindi.get("localization") or {}).get("untranslated", ())
        )
    return {
        "replies_checked": 2 * len(pairs),
        **dict(sorted(counts.items())),
        "held_items": len(kinds),
        "gentle_wordings_seen": len(shown_in),
        "replies_showing_each": dict(sorted(shown_in.items())),
    }


# --- v57 (NEXT-V142) -----------------------------------------------------------------------------

_REVIEW_AWAITED: Final = re.compile(
    r"review (?:of it )?(?:is )?pending|confirmation of it pending|(?:समीक्षा|पुष्टि) लंबित"
)


def _owner_final_counts(
    responses: list[dict[str, Any]], pages: list[tuple[dict[str, Any], dict[str, Any]]]
) -> dict[str, Any]:
    """Every reply of the flag-on pass and chart page, in English and Hindi: the texts that say a
    review by Pandit Shastri is awaited (none is), and the gentler wordings by their label."""
    from astrologer.localization.localize import localize_payload

    pairs = [(r["response"], localize_payload(r["response"])[0]) for r in responses] + pages
    counts: Counter[str] = Counter(
        {"texts_awaiting_his_review_english": 0, "texts_awaiting_his_review_hindi": 0}
    )
    labels: Counter[str] = Counter()
    for english, hindi in pairs:
        for side, data in (("english", english), ("hindi", hindi)):
            counts[f"texts_awaiting_his_review_{side}"] += sum(
                bool(_REVIEW_AWAITED.search(text)) for text in _strings_shown(data)
            )
            labels.update(item["label"] for item in _gentle_shown(data).values())
    return {
        "replies_checked": 2 * len(pairs),
        **dict(sorted(counts.items())),
        "gentle_wordings_by_label": dict(sorted(labels.items())),
    }


def _strings_shown(value: Any) -> Iterator[str]:
    """Every string of a response but the reader's own question."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            if key not in {"question", "followup", "original_question"}:
                yield from _strings_shown(item)
    elif isinstance(value, list):
        for item in value:
            yield from _strings_shown(item)


# --- v58 (NEXT-V150) -----------------------------------------------------------------------------

_V58_SENTENCE: Final = re.compile(r"(?<=[.!?।])\s+(?=[A-Z\"'(\u0900-\u097f])")
_DEVANAGARI: Final = re.compile("[\u0900-\u097f]")


def _held_ids() -> set[str]:
    from astrologer.knowledge.fear_sweep import HOLDS
    from astrologer.knowledge.gentle_wordings import shown_wordings

    return set(HOLDS) - set(shown_wordings())


def _repeats(texts: list[str]) -> int:
    said = Counter(sentence for text in texts for sentence in _V58_SENTENCE.split(text))
    return sum(count - 1 for count in said.values())


def _texts_say(responses: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Every reply of the flag-on pass that gained "What the texts say for your chart": its
    question and, answer by answer, the readings listed (these are v58's changed journeys; nothing
    else of a reply changes).  Then, in English and Hindi, what must be zero."""
    from astrologer.application.horoscope import english_violation, hindi_violations
    from astrologer.localization.localize import localize_payload

    held = _held_ids()
    rows: list[dict[str, Any]] = []
    kinds: Counter[str] = Counter()
    labels: Counter[str] = Counter()
    counts: Counter[str] = Counter(
        dict.fromkeys(
            (
                "english_fallbacks",
                "english_guard_violations",
                "held_items_shown",
                "hindi_guard_violations",
                "items_without_a_label",
                "sections_repeating_a_sentence",
                "untranslated_sentences",
            ),
            0,
        )
    )
    for number, reply in enumerate(responses, 1):
        response = reply["response"]
        analysis = response.get("analysis") or response
        sections = [
            answer["texts_say"]
            for answer in (analysis.get("answers") or [analysis])
            if answer.get("texts_say")
        ]
        if not sections:
            counts["replies_without_the_section"] += 1
            continue
        rows.append(
            {
                "id": f"TS{number:04d}",
                "question": reply["request"].get("question"),
                "answers": [
                    {
                        group["title"]: [item["reading_id"] for item in group["items"]]
                        for group in section["groups"]
                    }
                    for section in sections
                ],
            }
        )
        english = {"answers": [{"texts_say": section} for section in sections]}
        hindi, localization = localize_payload(english)
        counts["english_fallbacks"] += localization.fallback is not None
        counts["untranslated_sentences"] += len(localization.untranslated)
        for payload, language in ((english, "english"), (hindi, "hindi")):
            shown = [answer["texts_say"] for answer in payload["answers"]]
            groups = [group for section in shown for group in section["groups"]]
            items = [item for group in groups for item in group["items"]]
            fixed = [
                text
                for text in (
                    *(section.get("lead") for section in shown),
                    *(group.get(key) for group in groups for key in ("title", "note")),
                )
                if text
            ]
            for text in [*fixed, *(i["text"] for i in items), *(i.get("heading") for i in items)]:
                if not text:
                    continue
                if language == "english":
                    counts["english_guard_violations"] += english_violation(text) is not None
                else:
                    counts["hindi_guard_violations"] += len(hindi_violations(text))
            texts = [*(s.get("lead") or "" for s in shown), *(item["text"] for item in items)]
            texts += [group.get("note") or "" for group in groups]
            counts["sections_repeating_a_sentence"] += _repeats([t for t in texts if t]) > 0
            counts["items_without_a_label"] += sum(not item["label"] for item in items)
            if language == "english":
                counts["items"] += len(items)
                counts["held_items_shown"] += sum(item["reading_id"] in held for item in items)
                counts["areas_with_no_reading"] += sum(
                    group["scope"] == "area" and not group["items"] for group in groups
                )
                kinds.update(item["kind"] for item in items)
                labels.update(item["label"] for item in items)
    return rows, {
        "replies_checked": len(responses),
        "replies_with_the_section": len(rows),
        **dict(sorted(counts.items())),
        "items_by_kind": dict(sorted(kinds.items())),
        "items_by_label": dict(sorted(labels.items())),
    }


def _run_horoscope() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """The horoscope PDF's document for the eight synthetic births of the divisional-chart fixture,
    in English and Hindi: what it holds, and what must be zero."""
    from astrologer.api import horoscope as api
    from astrologer.application.horoscope import english_violation, hindi_violations
    from astrologer.composition.horoscope_models import HoroscopeDocument

    fixture = json.loads(VARGAS_FIXTURE.read_text())
    held = _held_ids()
    kept: list[HoroscopeDocument] = []
    original = api.render_horoscope

    def keep(document: HoroscopeDocument) -> bytes:
        kept.append(document)
        return original(document)

    api.render_horoscope = keep
    rows: list[dict[str, Any]] = []
    counts: Counter[str] = Counter(
        dict.fromkeys(
            (
                "english_fallbacks",
                "guard_violations",
                "held_readings",
                "pdfs_not_made",
                "readings_repeating_a_sentence",
                "readings_without_a_label",
                "untranslated_strings",
            ),
            0,
        )
    )
    try:
        client = TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=True)))
        for birth in fixture["births"]:
            for language in ("en", "hi"):
                reply = client.post(
                    "/api/v1/horoscope/pdf",
                    json={
                        "birth_input": birth["birth_input"],
                        "as_of": fixture["as_of"],
                        "language": language,
                    },
                )
                if reply.status_code != 200 or not reply.content.startswith(b"%PDF-"):
                    counts["pdfs_not_made"] += 1
                    continue
                document = kept[-1]
                strings = list(document.strings())
                readings = document.readings()
                counts["pdfs"] += 1
                counts["strings_checked"] += len(strings)
                counts["english_fallbacks"] += document.language != language
                counts["held_readings"] += sum(r.reading_id in held for r in readings)
                counts["readings_without_a_label"] += sum(not r.label for r in readings)
                counts["readings_repeating_a_sentence"] += _repeats([r.text for r in readings])
                for text in strings:
                    if language == "en":
                        counts["guard_violations"] += english_violation(text) is not None
                    else:
                        counts["guard_violations"] += len(hindi_violations(text))
                        counts["untranslated_strings"] += (
                            re.search("[A-Za-z]{2}", text) is not None
                            and _DEVANAGARI.search(text) is None
                        )
                rows.append(
                    {
                        "id": f"{birth['id']}-{language}",
                        "sections": [section.heading for section in document.sections],
                        "strings_sha256": hashlib.sha256("\n".join(strings).encode()).hexdigest(),
                        "readings": [reading.reading_id for reading in readings],
                    }
                )
    finally:
        api.render_horoscope = original
    return rows, dict(sorted(counts.items()))


# --- v59 (NEXT-V160) -----------------------------------------------------------------------------


def _run_house_lords() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """ "Your house lords" of the eight synthetic births, in English and Hindi: each lord, its
    placement and the readings shown, and what must be zero."""
    from astrologer.application.horoscope import english_violation, hindi_violations
    from astrologer.knowledge.house_lords import active_house_lords

    held = _held_ids() | {r.reading_id for r in active_house_lords().records if r.status == "HELD"}
    client = TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=True)))
    rows: list[dict[str, Any]] = []
    labels: Counter[str] = Counter()
    counts: Counter[str] = Counter(
        dict.fromkeys(
            (
                "english_fallbacks",
                "guard_violations",
                "held_readings",
                "readings_repeating_a_sentence",
                "readings_without_a_label",
                "untranslated_sentences",
            ),
            0,
        )
    )
    for birth in json.loads(VARGAS_FIXTURE.read_text())["births"]:
        for language in ("en", "hi"):
            page = client.post(
                "/api/v1/house-lords",
                json={"birth_input": birth["birth_input"], "language": language},
            ).json()
            readings = [reading for lord in page["lords"] for reading in lord["readings"]]
            shown = [page["lead"], page["note"], *(lord["heading"] for lord in page["lords"])]
            shown += [lord["note"] for lord in page["lords"] if lord.get("note")]
            shown += [reading["text"] for reading in readings]
            counts["pages"] += 1
            counts["readings"] += len(readings)
            counts["lords_with_a_reading"] += sum(bool(lord["readings"]) for lord in page["lords"])
            counts["held_readings"] += sum(r["reading_id"] in held for r in readings)
            counts["readings_without_a_label"] += sum(not r["label"] for r in readings)
            counts["readings_repeating_a_sentence"] += _repeats([r["text"] for r in readings])
            labels.update(reading["label"] for reading in readings)
            if language == "hi":
                localization = page["localization"]
                counts["english_fallbacks"] += localization.get("fallback") is not None
                counts["untranslated_sentences"] += len(localization["untranslated"])
                counts["guard_violations"] += sum(len(hindi_violations(text)) for text in shown)
            else:
                counts["guard_violations"] += sum(
                    english_violation(text) is not None for text in shown
                )
            rows.append(
                {
                    "id": f"{birth['id']}-{language}",
                    "lords": [
                        {
                            "house": lord["house"],
                            "in_house": lord["placement_house"],
                            "readings": [reading["reading_id"] for reading in lord["readings"]],
                        }
                        for lord in page["lords"]
                    ],
                }
            )
    return rows, {**dict(sorted(counts.items())), "readings_by_label": dict(sorted(labels.items()))}


def _say_once_counts(responses: list[dict[str, Any]]) -> dict[str, int]:
    """In every reply of the flag-on pass, the calculated dignity lines the natal section says and
    the chart factors say again (none).  The overview's own repeats are the web's to leave out."""
    counts = Counter(answers_checked=0, dignity_lines_said_twice=0)
    for reply in responses:
        analysis = reply["response"].get("analysis") or reply["response"]
        for answer in analysis.get("answers") or [analysis]:
            sections = answer.get("consultation_sections") or []
            counts["answers_checked"] += 1
            lines = [
                sentence
                for section in sections
                for item in section.get("synthesis_sentences") or []
                for sentence in _V58_SENTENCE.split(item["text"])
                if sentence.startswith("Calculated fact (sign dignity)")
            ]
            counts["dignity_lines_said_twice"] += len(lines) - len(set(lines))
    return dict(sorted(counts.items()))


# --- v60 (NEXT-V170) -----------------------------------------------------------------------------


# One synthetic birth of the fixtures with the 10th lord in the 7th house and one in the 8th.
_TENTH_LORD_BIRTHS: Final = ((VARGAS_FIXTURE, "V05", 7), (YOGAS_FIXTURE, "YB07", 8))
TENTH_LORD_QUESTIONS: Final = (
    "What does my chart say about my career?",
    "What does 2027 look like for my career?",
)


def _run_tenth_lord() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """The 10th lord in the 7th (Pandit Shastri's own reading) and in the 8th (held), in the
    answers and among the house lords, in English and Hindi: what shows, and what must be zero."""
    from astrologer.application.horoscope import english_violation, hindi_violations

    rule = "bphs.d1.house_lord.10.equals_{}.v1"
    client = TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=True)))
    rows: list[dict[str, Any]] = []
    counts: Counter[str] = Counter(
        dict.fromkeys(
            (
                "english_fallbacks",
                "guard_violations",
                "held_readings",
                "readings_repeating_a_sentence",
                "readings_without_a_label",
                "untranslated_sentences",
            ),
            0,
        )
    )
    for fixture, birth_id, house in _TENTH_LORD_BIRTHS:
        births = json.loads(fixture.read_text())["births"]
        birth = next(item["birth_input"] for item in births if item["id"] == birth_id)
        for language in ("en", "hi"):
            page = client.post(
                "/api/v1/house-lords", json={"birth_input": birth, "language": language}
            ).json()
            lord = page["lords"][9]
            assert lord["placement_house"] == house
            for question in TENTH_LORD_QUESTIONS:
                reply = client.post(
                    "/api/v1/analyze",
                    json={
                        "birth_input": birth,
                        "question": question,
                        "as_of": "2026-12-28T00:00:00Z",
                        "language": language,
                    },
                ).json()
                (answer,) = reply["answers"]
                groups = (answer.get("texts_say") or {}).get("groups", [])
                items = [item for group in groups for item in group["items"]]
                shown = [
                    item
                    for item in [*items, *lord["readings"]]
                    if item["reading_id"] == rule.format(house)
                ]
                texts = [answer["answer"], *(item["text"] for item in items)]
                counts["answers"] += 1
                counts["readings_shown"] += len(shown)
                counts["held_readings"] += len(shown) if house == 8 else 0
                counts["readings_without_a_label"] += sum(
                    not (item["label"] and item.get("reviewed_on")) for item in shown
                )
                counts["readings_repeating_a_sentence"] += _repeats([i["text"] for i in items])
                if language == "hi":
                    localization = reply["localization"]
                    counts["english_fallbacks"] += localization.get("fallback") is not None
                    counts["untranslated_sentences"] += len(localization["untranslated"])
                    counts["guard_violations"] += sum(len(hindi_violations(t)) for t in texts)
                else:
                    counts["guard_violations"] += sum(
                        english_violation(text) is not None for text in texts
                    )
                rows.append(
                    {
                        "id": f"{birth_id}-{language}-{TENTH_LORD_QUESTIONS.index(question) + 1}",
                        "question": question,
                        "in_house": house,
                        "answer": answer["answer"],
                        "shown": [
                            {key: item.get(key) for key in ("text", "label", "reviewed_on")}
                            for item in shown
                        ],
                    }
                )
    return rows, dict(sorted(counts.items()))


# --- v61 (NEXT-V180) -----------------------------------------------------------------------------

_IN_SHORT_ZERO: Final = (
    "english_fallbacks",
    "english_guard_violations",
    "former_name_shown",
    "hindi_guard_violations",
    "sentences_said_twice",
    "summaries_of_another_length",
    "untranslated_sentences",
)


def _check_summary(counts: Counter[str], sentences: list[str], beside: str, language: str) -> None:
    from astrologer.application.horoscope import english_violation, hindi_violations

    counts["summaries"] += 1
    counts["sentences"] += len(sentences)
    counts["summaries_of_another_length"] += not 2 <= len(sentences) <= 4
    counts["sentences_said_twice"] += len(sentences) - len(set(sentences))
    counts["sentences_said_twice"] += sum(sentence in beside for sentence in sentences)
    for sentence in sentences:
        if language == "en":
            counts["english_guard_violations"] += english_violation(sentence) is not None
        else:
            counts["hindi_guard_violations"] += len(hindi_violations(sentence))


def _without_in_short(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _without_in_short(item) for k, item in value.items() if k != "in_short"}
    if isinstance(value, list):
        return [_without_in_short(item) for item in value]
    return value


def _in_short(responses: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Every reply of the flag-on pass that gained an "In short" (v61's changed journeys; nothing
    else of a reply changes), with its sentences; and, in both languages, what must be zero."""
    from astrologer.localization.localize import localize_payload

    rows: list[dict[str, Any]] = []
    counts: Counter[str] = Counter(dict.fromkeys(_IN_SHORT_ZERO, 0))
    for number, reply in enumerate(responses, 1):
        response = reply["response"]
        analysis = response.get("analysis") or response
        answers = analysis.get("answers") or [analysis]
        for answer in answers:
            # A summary stands above "What the texts say", and nowhere else.
            has_section = bool(answer.get("texts_say"))
            counts["answers_with_only_one_of_the_two"] += has_section != bool(
                answer.get("in_short")
            )
        summaries = [answer["in_short"] for answer in answers if answer.get("in_short")]
        if not summaries:
            counts["replies_without_a_summary"] += 1
            continue
        rows.append(
            {
                "id": f"IS{number:04d}",
                "question": reply["request"].get("question"),
                "in_short": summaries,
            }
        )
        beside = json.dumps(_without_in_short(analysis), ensure_ascii=False)
        hindi, localization = localize_payload({"answers": [{"in_short": s} for s in summaries]})
        counts["english_fallbacks"] += localization.fallback is not None
        counts["untranslated_sentences"] += len(localization.untranslated)
        for summary in summaries:
            _check_summary(counts, summary, beside, "en")
        for answer in hindi["answers"]:
            _check_summary(counts, answer["in_short"], "", "hi")
    return rows, {"replies_checked": len(responses), **dict(sorted(counts.items()))}


def _run_in_short() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """The chart page's and the match's summaries for the eight births of the divisional-chart
    fixture, in English and Hindi, as a reader sees them: under the app's own name."""
    from astrologer.common import brand

    fixture = json.loads(VARGAS_FIXTURE.read_text())
    births = [(item["id"], item["birth_input"]) for item in fixture["births"]]
    client = TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=True)))
    rows: list[dict[str, Any]] = []
    counts: Counter[str] = Counter(dict.fromkeys(_IN_SHORT_ZERO, 0))
    recorded, brand.shown = brand.shown, AS_READERS_SEE
    try:
        for index, (birth_id, birth) in enumerate(births):
            other = births[(index + 1) % len(births)][1]
            asked: dict[str, dict[str, Any]] = {
                "in-short": {"birth_input": birth, "as_of": fixture["as_of"]},
                "house-lords": {"birth_input": birth},
                "yogas": {"birth_input": birth},
                "transits": {"birth_input": birth, "date": fixture["as_of"][:10]},
                "vargas": {"birth_input": birth},
                "matching": {"first": birth, "second": other, "first_side": "bride"},
            }
            for language in ("en", "hi"):
                for path, body in asked.items():
                    reply = client.post(f"/api/v1/{path}", json={**body, "language": language})
                    assert reply.status_code == 200, (path, reply.text[:200])
                    counts["former_name_shown"] += brand.FORMER_NAME in reply.text
                    page = reply.json()
                    if language == "hi":
                        counts["english_fallbacks"] += (
                            page["localization"].get("fallback") is not None
                        )
                        counts["untranslated_sentences"] += len(
                            page["localization"]["untranslated"]
                        )
                    summaries = (
                        {name: page[name] for name in ("chart", "dasha")}
                        if path == "in-short"
                        else {path: page.get("in_short", [])}
                    )
                    rest = json.dumps(_without_in_short(page), ensure_ascii=False)
                    for section, summary in summaries.items():
                        if not summary:
                            continue
                        beside = "" if path == "in-short" else rest
                        _check_summary(counts, summary, beside, language)
                        rows.append({"id": f"{birth_id}-{language}-{section}", "in_short": summary})
    finally:
        brand.shown = recorded
    return rows, dict(sorted(counts.items()))


# --- v64 (NEXT-VOICE) ----------------------------------------------------------------------------

_VOICE_ZERO: Final = (
    "answers_without_a_voice",
    "english_fallbacks",
    "english_guard_violations",
    "hindi_guard_violations",
    "readings_not_shown_by_the_answer",
    "untranslated_sentences",
)


def _voice_guards(text: str) -> bool:
    """Whether a sentence outside the fixed lines fails a guard."""
    from astrologer.application.horoscope import english_violation
    from astrologer.application.voice import _FIXED, _SENTENCE

    return any(
        sentence not in _FIXED and english_violation(sentence) is not None
        for sentence in _SENTENCE.split(text)
    )


def _voice(responses: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Every reply of the flag-on pass that gained a voice (v64's changed journeys; nothing else of
    a reply changes): its question, each answer's paragraphs and the questions offered; and, in both
    languages, what must be zero."""
    from astrologer.composition.hindi_guard import hindi_guard_violations
    from astrologer.localization.localize import localize_payload

    rows: list[dict[str, Any]] = []
    counts: Counter[str] = Counter(dict.fromkeys(_VOICE_ZERO, 0))
    for number, reply in enumerate(responses, 1):
        response = reply["response"]
        analysis = response.get("analysis") or response
        answers = analysis.get("answers") or []
        voiced = [answer["voice"] for answer in answers if answer.get("voice")]
        counts["answers_without_a_voice"] += len(answers) - len(voiced)
        if not voiced:
            counts["replies_without_an_answer"] += 1
            continue
        rows.append(
            {
                "id": f"VO{number:04d}",
                "question": reply["request"].get("question"),
                "voices": [
                    {
                        "paragraphs": [p["text"] for p in voice["paragraphs"]],
                        "reading_ids": voice["reading_ids"],
                        "follow_ups": [f["question"] for f in voice["follow_ups"]],
                    }
                    for voice in voiced
                ],
            }
        )
        for answer in answers:
            voice = answer.get("voice")
            if not voice:
                continue
            counts["voices"] += 1
            words = sum(len(p["text"].split()) for p in voice["paragraphs"])
            whole = any(p["kind"] == "chart" for p in voice["paragraphs"])
            counts["whole_answers"] += whole
            counts["whole_answers_over_200_words"] += whole and words > 200
            counts["whole_answers_under_120_words"] += whole and words < 120
            shown = {
                item["reading_id"]
                for group in (answer.get("texts_say") or {}).get("groups", ())
                for item in group["items"]
            }
            counts["readings_not_shown_by_the_answer"] += len(set(voice["reading_ids"]) - shown)
            counts["english_guard_violations"] += sum(
                _voice_guards(p["text"]) for p in voice["paragraphs"] if p["kind"] != "reply"
            )
        hindi, localization = localize_payload({"answers": [{"voice": v} for v in voiced]})
        counts["english_fallbacks"] += localization.fallback is not None
        counts["untranslated_sentences"] += len(localization.untranslated)
        for answer in hindi["answers"]:
            for paragraph in answer["voice"]["paragraphs"]:
                counts["hindi_guard_violations"] += len(hindi_guard_violations(paragraph["text"]))
    return rows, {"replies_checked": len(responses), **dict(sorted(counts.items()))}


# --- v65 (NEXT-V192) -----------------------------------------------------------------------------


def _run_owner_questions() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """The fifteen questions the owner asked and their thirty paraphrases, in both reply languages,
    alone and after a Property answer: what comes first, the questions offered next, and what must
    be zero."""
    from owner_questions import CASES, COMPARISON, INTERNAL, NO_DATE, sentences

    API_MODULE.consultation_store = ConsultationStore()
    client = TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=True)))
    birth = {
        "birth_date": "1991-08-20",
        "birth_time": "22:00:00",
        "timezone": "Asia/Kolkata",
        "latitude": 28.6139,
        "longitude": 77.209,
    }
    zero = (
        "answers_with_a_sentence_twice",
        "answers_with_comparison_wording",
        "answers_with_more_than_one_no_date_line",
        "cases_without_three_questions_next",
        "replies_with_internal_words",
        "replies_with_more_than_one_answer",
        "untranslated_sentences",
    )
    rows: list[dict[str, Any]] = []
    counts: Counter[str] = Counter(dict.fromkeys(zero, 0))
    for number, (topic, want, question) in enumerate(CASES, 1):
        for language in ("en", "hi"):
            for inside in (False, True):
                body: dict[str, Any] = {
                    "birth_input": birth,
                    "as_of": "2026-12-29T06:30:00Z",
                    "language": language,
                }
                if inside:
                    first = {**body, "question": "What does my chart say about property?"}
                    _, opened = _post(client, first)
                    assert opened is not None
                    body["consultation_id"] = opened["state"]["consultation_id"]
                _, reply = _post(client, {**body, "question": question})
                assert reply is not None, question
                answers = (reply.get("analysis") or {}).get("answers") or []
                voices = [answer["voice"] for answer in answers if answer.get("voice")]
                texts = [" ".join(p["text"] for p in voice["paragraphs"]) for voice in voices]
                said = " ".join(texts) or reply.get("reply") or ""
                offered = [f["question"] for voice in voices for f in voice["follow_ups"]] or [
                    choice["question"] for choice in reply.get("choices") or ()
                ]
                counts["replies"] += 1
                counts["replies_with_internal_words"] += bool(INTERNAL.search(said))
                counts["replies_with_more_than_one_answer"] += len(answers) > 1
                counts["answers_with_comparison_wording"] += any(x in said for x in COMPARISON)
                parts = sentences(said)
                counts["answers_with_a_sentence_twice"] += len(parts) != len(set(parts))
                counts["answers_with_more_than_one_no_date_line"] += (
                    max(sum(said.count(line) for line in lines) for lines in NO_DATE) > 1
                )
                # Distress has the helplines and nothing to tap beside them.
                counts["cases_without_three_questions_next"] += (
                    len(offered) != 3 and want != "distress"
                )
                counts["untranslated_sentences"] += len(
                    (reply.get("localization") or {}).get("untranslated") or ()
                )
                rows.append(
                    {
                        "id": f"OQ{number:02d}-{language}-{'inside' if inside else 'fresh'}",
                        "topic": topic,
                        "question": question,
                        "says": texts or [said],
                        "offers": offered,
                    }
                )
    return rows, dict(sorted(counts.items()))


# --- v62 (NEXT-V181) -----------------------------------------------------------------------------


def _run_pdf_layout() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """The page each section of the horoscope PDF starts on, for the eight births of the
    divisional-chart fixture in English and Hindi (v62's changed journeys), and what must be
    zero."""
    from io import BytesIO

    from pypdf import PdfReader

    fixture = json.loads(VARGAS_FIXTURE.read_text())
    client = TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=True)))
    rows: list[dict[str, Any]] = []
    counts: Counter[str] = Counter(
        dict.fromkeys(("near_empty_pages", "pdfs_over_14_pages", "sections_missing"), 0)
    )
    for birth in fixture["births"]:
        for language in ("en", "hi"):
            reply = client.post(
                "/api/v1/horoscope/pdf",
                json={
                    "birth_input": birth["birth_input"],
                    "as_of": fixture["as_of"],
                    "language": language,
                },
            )
            assert reply.status_code == 200, reply.text[:200]
            reader = PdfReader(BytesIO(reply.content))
            starts = [reader.get_destination_page_number(e) + 1 for e in reader.outline]  # type: ignore[arg-type, operator]
            counts["pdfs"] += 1
            counts["pdfs_over_14_pages"] += len(reader.pages) > 14
            counts["sections_missing"] += 10 - len(starts)
            counts["near_empty_pages"] += sum(
                len([line for line in page.extract_text().splitlines() if line.strip()]) < 10
                for page in reader.pages[1:-1]  # The last holds the poster.
            )
            rows.append(
                {
                    "id": f"{birth['id']}-{language}",
                    "pages": len(reader.pages),
                    "section_pages": starts,
                }
            )
    return rows, dict(sorted(counts.items()))


def as_recorded(text: str, *, hindi: bool | None = None) -> str:
    """The journeys compare replies with the approved records, which keep the app's former name
    (``common.brand``; under pytest: ``conftest._replies_as_recorded``)."""
    return text


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error(f"output already exists; choose a new path: {args.output}")
    importlib.import_module("astrologer.common.brand").shown = as_recorded
    output = run()
    with args.output.open("x") as destination:
        destination.write(json.dumps(output, indent=2, sort_keys=True) + "\n")
    print(json.dumps(output["counts"], indent=2))
