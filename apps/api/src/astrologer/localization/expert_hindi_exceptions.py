"""NEXT-HINDI-02: the approved exceptions to the Hindi guard for the expert-held Hindi drafts.

A Hindi draft of an expert-held text (``localization.expert_hindi``) may contain a word on one of
the Hindi guard lists only where the English says the same: the word is **negated** as the English
negates it ("गारंटी नहीं देता", "does not guarantee"), or it is the **source**'s own word ("पूजा"
for "worship", "शुभ" where the English quotes शुभ).  Each such word is listed here for its item,
with the English it renders, so that an approved draft (``knowledge.hindi_expert_texts``) can be
shown although the guard would stop it; any other guard word keeps the item from being approved
or shown.  Keyed by the first 16 hex digits of the English text's SHA-256 (the item and source id
in the comment).  Every entry is tested (``tests/test_hindi_02.py``): its English contains the
phrase, its draft contains the word, a negated word has its negation beside it, and each draft's
guard words are exactly its exceptions.  Nothing here approves anything.
"""

from dataclasses import dataclass
from typing import Final, Literal


@dataclass(frozen=True)
class GuardException:
    """One Hindi guard word allowed in one item's Hindi, and why."""

    word: str
    """The guard and its word, as :func:`composition.hindi_guard.hindi_guard_violations` reports
    it ("hindi_certainty:गारंटी")."""
    kind: Literal["negation", "source"]
    english: str
    """A negation: the English words that negate it.  A source word: the English word it renders."""


EXCEPTIONS: Final[dict[str, tuple[GuardException, ...]]] = {
    # 1.1 `bphs.bhavesha-phala.11th-lord.9-or-10.interpretation`
    "d83cad041f8e07b7": (
        GuardException("hindi_judgement:अनुकूल", "source", "favorable"),
        GuardException("hindi_certainty:अवश्य", "negation", "does not independently assert"),
        GuardException("hindi_certainty:होगा", "negation", "does not independently assert"),
    ),
    # 1.2 `bphs.bhavesha-phala.10th-lord.4-or-10.interpretation`
    "1d08628b55696474": (
        GuardException("hindi_remedy:पूजा", "source", "worship"),
        GuardException("hindi_certainty:गारंटी", "negation", "does not guarantee"),
    ),
    # 1.3 `bphs.bhavesha-phala.10th-lord.5-or-11.interpretation`
    "8d6e4a956285f1cc": (
        GuardException("hindi_certainty:गारंटी", "negation", "does not guarantee"),
    ),
    # 1.4 `bphs.bhavesha-phala.10th-lord.6-or-12.interpretation`
    "0504f8c5ca96df78": (
        GuardException("hindi_fear:कठिनाई", "source", "difficulty"),
        GuardException("hindi_fear:पीड़ा", "source", "affliction"),
        GuardException("hindi_certainty:गारंटी", "negation", "does not guarantee"),
    ),
    # 1.5 `bphs.bhavesha-phala.10th-lord.9.interpretation`
    "af77fd28d2cbd0ac": (
        GuardException("hindi_judgement:अच्छे", "source", "good companions"),
        GuardException("hindi_remedy:पूजा", "source", "worship"),
        GuardException("hindi_certainty:गारंटी", "negation", "does not guarantee"),
    ),
    # 1.6 `bphs.bhavesha-phala.10th-lord.4-or-10.interpretation.v2`
    "270941361b044ffa": (GuardException("hindi_remedy:पूजा", "source", "worship"),),
    # 1.8 `bphs.bhavesha-phala.10th-lord.6-or-12.interpretation.v2`
    "71638b061edcc322": (
        GuardException("hindi_fear:कठिनाई", "source", "difficulty"),
        GuardException("hindi_fear:पीड़ा", "source", "affliction"),
    ),
    # 1.9 `bphs.bhavesha-phala.10th-lord.9.interpretation.v2`
    "09488ef8551254cb": (
        GuardException("hindi_judgement:अच्छे", "source", "good companions"),
        GuardException("hindi_remedy:पूजा", "source", "worship"),
    ),
    # 1.14 `bphs.sukhesha-phala.4th-lord.1-or-7.education.interpretation.v1`
    "79f8cc5a4d855237": (
        GuardException("hindi_certainty:गारंटी", "negation", "does not guarantee"),
    ),
    # 1.15 `bphs.sutesha-phala.5th-lord.11.education.interpretation.v1`
    "2fddea0446dd9f00": (
        GuardException("hindi_certainty:गारंटी", "negation", "does not guarantee"),
    ),
    # 1.17 `bphs.bhavesha-phala.6th-lord.9.business.interpretation.v1`
    "a39716d606ff4e3c": (
        GuardException(
            "hindi_fear:हानि", "negation", "does not establish business success, profit or loss"
        ),
    ),
    # 1.18 `bphs.sutesha-phala.5th-lord.11.children.interpretation.v1`
    "28036f03c2793a08": (
        GuardException("hindi_certainty:गारंटी", "negation", "does not guarantee"),
    ),
    # 1.19 `bphs.labhesha-phala.11th-lord.2-or-5.children.interpretation.v1`
    "867bb716a4b41c79": (
        GuardException("hindi_certainty:गारंटी", "negation", "does not guarantee"),
    ),
    # 1.20 `bphs.karmeshas-phala.10th-lord.5-or-11.children.interpretation.v1`
    "adc0b74648f0c065": (
        GuardException("hindi_certainty:गारंटी", "negation", "does not guarantee"),
    ),
    # 1.21 `bphs.karmeshas-phala.10th-lord.4-or-10.spirituality.interpretation.v1`
    "58110ed6a14f3098": (GuardException("hindi_remedy:पूजा", "source", "worship"),),
    # 1.22 `bphs.karmeshas-phala.10th-lord.9.spirituality.interpretation.v1`
    "3dadc9a42e066c67": (GuardException("hindi_remedy:पूजा", "source", "worship"),),
    # 1.26 `bphs.karmeshas-phala.10th-lord.9.friends.interpretation.v1`
    "c42453bd702679d7": (
        GuardException("hindi_judgement:अच्छे", "source", "good companions"),
        GuardException("hindi_certainty:गारंटी", "negation", "does not guarantee"),
    ),
    # 1.31 `bphs.bhavesha-phala.10th-lord.6-or-12.career.interpretation.admit02`
    # NEXT-V121: the source's words for work of the 6th and 12th houses (the owner's calibration).
    "5db4c39552a33742": (
        GuardException(
            "hindi_judgement:प्रतिकूल", "negation", "not by itself an adverse career indication"
        ),
        GuardException("hindi_fear_sweep:विवाद", "source", "disputes"),
        GuardException("hindi_fear_sweep:विरोध", "source", "overcoming opposition"),
        GuardException("hindi_fear_sweep:व्यय", "source", "expenditure of effort"),
    ),
    # 1.32 `bphs.bhavesha-phala.10th-lord.9.career.interpretation.admit02`
    "4453cd52f9adbf15": (
        GuardException("hindi_judgement:अच्छे", "source", "good companions"),
        GuardException("hindi_remedy:पूजा", "source", "worship"),
    ),
    # 1.34 `bphs.bhavesha-phala.6th-lord.9.business.interpretation.admit02`
    "6f9238cfffb6ec4e": (
        GuardException(
            "hindi_fear:हानि", "negation", "does not establish business success, profit or loss"
        ),
    ),
    # 1.35 `bphs.bhavesha-phala.10th-lord.4-or-10.in-4.interpretation.admit02`
    "e81650c8a8742149": (GuardException("hindi_remedy:पूजा", "source", "worship"),),
    # 1.36 `bphs.bhavesha-phala.10th-lord.4-or-10.in-10.interpretation.admit02`
    "4ee85bba5be4f5c8": (GuardException("hindi_remedy:पूजा", "source", "worship"),),
    # 1.39 `None`
    "4cb0ec7e373918a2": (
        GuardException("hindi_certainty:गारंटी", "negation", "does not guarantee"),
    ),
    # 1.40 `None`
    "1a3cd5c25eb55356": (
        GuardException("hindi_certainty:गारंटी", "negation", "does not guarantee"),
    ),
    # 2.1 `bphs.d1.house_lord.11.in_9_or_10.v1`
    "1e0e71fac6cfba91": (
        GuardException(
            "hindi_certainty:अवश्य", "negation", "does not say every stated result must happen"
        ),
        GuardException(
            "hindi_certainty:होगा", "negation", "does not say every stated result must happen"
        ),
    ),
    # 2.3 `bphs.d1.house_lord.10.in_6_or_12.v1`
    "9d30b19426f3614d": (
        GuardException("hindi_fear:चेतावनी", "negation", "not by itself a career warning"),
        GuardException("hindi_fear_sweep:विवाद", "source", "disputes"),
        GuardException("hindi_fear_sweep:विरोध", "source", "overcoming opposition"),
    ),
    # 2.4 `bphs.d1.house_lord.10.equals_9.v1`
    "e98685d4d4f41cef": (GuardException("hindi_remedy:पूजा", "source", "worship"),),
    # 2.12 `bphs.d1.house_lord.6.in_9.business.v1`
    "0770897ed41b9942": (
        GuardException(
            "hindi_fear:हानि", "negation", "does not establish business success, profit, loss"
        ),
    ),
    # 2.15 `bphs.d1.house_lord.10.in_4_or_10.spirituality.v1`
    "200cab88003975ad": (GuardException("hindi_remedy:पूजा", "source", "worship"),),
    # 2.16 `bphs.d1.house_lord.10.equals_9.spirituality.v1`
    "fc147f2e4d8af568": (GuardException("hindi_remedy:पूजा", "source", "worship"),),
    # 2.20 `bphs.d1.house_lord.10.equals_9.friends.v1`
    "f2212d83360bb143": (
        GuardException("hindi_certainty:पक्का", "negation", "not a firm reading"),
        GuardException("hindi_certainty:गारंटी", "negation", "does not guarantee"),
    ),
    # 2.22 `bphs.d1.house_lord.10.equals_4.v1`
    "3dc3b944b2ff35a0": (GuardException("hindi_remedy:पूजा", "source", "worship"),),
    # 2.23 `bphs.d1.house_lord.10.equals_10.v1`
    "d52c120643480e6d": (GuardException("hindi_remedy:पूजा", "source", "worship"),),
    # 2.25 `bphs.timing.vimshottari.career.10th_lord.in_4.md.v1`
    "f2c92d8e73e0b442": (
        GuardException("hindi_certainty:गारंटी", "negation", "does not guarantee"),
    ),
    # 2.26 `bphs.timing.vimshottari.career.moon_md.venus_ad.own_or_exaltation.v1`
    "62e6b19fe5380baf": (
        GuardException("hindi_certainty:गारंटी", "negation", "does not guarantee"),
    ),
    # 2.35 `provisional.bphs.d1.house_lord.5.equals_10.children.v1`
    "f5be03ed76b6c8f2": (
        GuardException("hindi_certainty:होगी", "negation", "does not say whether"),
    ),
    # 2.38 `provisional.bphs.d1.house_lord.5.equals_9.children.v1`
    "980bb238b7bd871b": (
        GuardException("hindi_certainty:होगी", "negation", "does not say whether"),
    ),
    # 2.42 `provisional.bphs.timing.career.exchange_4_10.4th_lord.md.v1`
    "904505106b7db07b": (GuardException("hindi_judgement:शुभ", "source", "शुभ"),),
    # 2.43 `provisional.bphs.timing.career.exchange_4_10.10th_lord.md.v1`
    "6679009cd995f397": (GuardException("hindi_judgement:शुभ", "source", "शुभ"),),
    # 2.47 `provisional.bphs.timing.career.5th_lord.joined_10th_lord.md.v1`
    "d848c8c8e6b5e267": (GuardException("hindi_judgement:शुभ", "source", "शुभ"),),
    # 3.5 `career.natal.lord10_in_5`
    "47d82d822038c91f": (GuardException("hindi_judgement:अनुकूल", "source", "suits"),),
    # 3.6 `career.natal.lord10_in_6`
    "6a446f718028d197": (
        GuardException(
            "hindi_judgement:प्रतिकूल", "negation", "not by itself an adverse career indication"
        ),
        GuardException("hindi_fear_sweep:विरोध", "source", "opposition"),
    ),
    # 3.10 `career.natal.lord10_in_12`
    "63f09fc9ef39d336": (
        GuardException(
            "hindi_judgement:प्रतिकूल", "negation", "not by itself an adverse career indication"
        ),
    ),
    # 3.17 `marriage.dasha.antardasha_of_lord7`
    "e33b0e0ea7f17359": (
        GuardException("hindi_fatalism:पहले से तय", "negation", "not of an event fixed in advance"),
    ),
    # NEXT-V11-REVIEWED: the readings still shown (``localization.reading_hindi``).
    # `matching.koota.gana.v1`
    "eec40694224e532a": (
        GuardException("hindi_fear_sweep:स्वास्थ्य", "negation", "rather than to health"),
    ),
    # `varga.d7.subject.v1`
    "c0affda4c5302f3b": (
        GuardException("hindi_child_sex:पुत्र", "source", "पुत्र"),
        GuardException("hindi_fear_sweep:संतान की संख्या", "negation", "does not read from it"),
    ),
    # `provisional.bphs.d1.house_lord.5.equals_10.children.v1`
    "011dedafce79a279": (
        GuardException("hindi_certainty:होगी", "negation", "does not say whether"),
        GuardException("hindi_child_sex:पुत्र", "source", "पुत्र"),
    ),
    # `provisional.bphs.d1.house_lord.5.equals_9.children.v1`
    "943e9811b67bc79f": (
        GuardException("hindi_certainty:होगी", "negation", "does not say whether"),
        GuardException("hindi_child_sex:पुत्र", "source", "पुत्र"),
    ),
    # `provisional.signification.bhava.5.progeny`
    "712009e1a75e5cb5": (GuardException("hindi_child_sex:पुत्र", "source", "पुत्र"),),
    # `provisional.signification.graha.jupiter.progeny`
    "355404a060114fac": (GuardException("hindi_child_sex:पुत्र", "source", "पुत्र"),),
    # `provisional.bphs.timing.career.exchange_4_10.4th_lord.md.v1`
    "898ad09a80af7557": (GuardException("hindi_judgement:शुभ", "source", "शुभ"),),
    # `provisional.bphs.timing.career.exchange_4_10.10th_lord.md.v1`
    "e934a48f914299f2": (GuardException("hindi_judgement:शुभ", "source", "शुभ"),),
    # `provisional.bphs.timing.career.5th_lord.joined_10th_lord.md.v1`
    "b4fd42c47bbd2787": (GuardException("hindi_judgement:शुभ", "source", "शुभ"),),
}
"""75 words in 53 items."""


def allowed_words(english_sha256: str) -> frozenset[str]:
    """The guard words allowed in the Hindi of the item whose English has this SHA-256."""
    return frozenset(item.word for item in EXCEPTIONS.get(english_sha256[:16], ()))
