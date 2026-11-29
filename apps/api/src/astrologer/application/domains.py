"""NEXT-WEALTH-01: the domain registry.

Each answered domain has one :class:`~astrologer.application.domain_pipeline.DomainConfig`:
its houses (whose lords are the domain lords), kārakas, signification tag and composer.

* **Career** (``composer="career"``, NEXT-CONSOLIDATE-01): the 10th house, the Career
  signification tag and the reviewed Career stages (``application.career_domain``: reviewed
  timing rules, the year answer and glance, Period themes, comparisons) run by the template.
* **Marriage**, **Wealth**, (NEXT-PROPERTY-01) **Property**, (NEXT-CHILDREN-01) **Children**
  and (NEXT-EDUCATION-01) **Education** (``composer="generic"``): the generic domain pipeline.

Every other domain keeps the natal contextual answer (``application.detailed_answer``).
"""

from typing import Final

from astrologer.application.career_domain import CAREER_DOMAIN
from astrologer.application.children_domain import CHILDREN_DOMAIN
from astrologer.application.domain_pipeline import DomainConfig
from astrologer.application.education import EDUCATION_DOMAIN
from astrologer.application.marriage import MARRIAGE_DOMAIN
from astrologer.application.property import PROPERTY_DOMAIN
from astrologer.application.wealth import WEALTH_DOMAIN
from astrologer.questions.models import QuestionDomain

__all__ = ["CAREER_DOMAIN", "DOMAIN_CONFIGS", "comparison_domains", "domain_config"]

DOMAIN_CONFIGS: Final[dict[QuestionDomain, DomainConfig]] = {
    config.domain: config
    for config in (
        CAREER_DOMAIN,
        MARRIAGE_DOMAIN,
        WEALTH_DOMAIN,
        PROPERTY_DOMAIN,
        CHILDREN_DOMAIN,
        EDUCATION_DOMAIN,
    )
}


def domain_config(domain: QuestionDomain) -> DomainConfig | None:
    """The registered configuration of ``domain``, or None (natal contextual answer only)."""
    return DOMAIN_CONFIGS.get(domain)


def comparison_domains() -> tuple[QuestionDomain, ...]:
    """NEXT-CONSOLIDATE-01: the domains whose stages include a year-vs-year comparison (only
    Career today), in registry order."""
    return tuple(
        domain
        for domain, config in DOMAIN_CONFIGS.items()
        if config.stages is not None and config.stages.comparison is not None
    )
