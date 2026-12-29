# AstroAtul disclaimer

> **Reviewed by the owner's lawyer, who raised no concerns** (owner's statement, 2026-12-11; written
> confirmation kept by the owner). The review covered the owner's PCPNDT Act position, which the
> child's-sex line restates (open item 22c, closed).
> The app shows the short form in the page footer and the full form on the About page
> (`apps/web/src/lib/privacy.ts`: `DISCLAIMER_SHORT`, `DISCLAIMER_POINTS`); change both
> together. The bracketed item at the end is still for the owner to complete.

## Short form (page footer)

Astrology is interpretive, not scientific certainty. AstroAtul gives no medical, legal or financial
advice and does not predict a child's sex.

## Full form (About page)

- Astrology is an interpretive tradition, not a science. AstroAtul's chart positions are
  calculated; what they mean is interpretation, and no answer is a prediction or a certainty.
- AstroAtul does not give medical, mental-health, legal, financial or investment advice. For
  health questions please consult a doctor; for legal or money decisions, a qualified
  professional.
- AstroAtul does not predict, and will not hint at, the sex of a child.
- If you are in distress, please talk to someone you trust, or call Tele-MANAS on 14416 (free,
  24 hours, India). In immediate danger, call 112.
- Decisions you make remain your own. Please do not rely on AstroAtul alone for anything important.

## How the app enforces it (for the reviewer)

- Health, illness, longevity, death, surgery, medicine and mental-health questions get one
  fixed line and no astrological answer; distress wording gets the Tele-MANAS line
  (`application/health.py`, owner-approved wording, checklist L5).
- Child's-sex questions get "AstroAtul does not predict a child's sex."; fertility, pregnancy and
  related questions get one out-of-scope line (`questions/children_scope.py`).
- Investment, amounts, prices, buy/sell advice and legal matters are out of scope in the Wealth
  and Property answers; a domain answer ends with one closing non-prediction sentence.

[Lawyer: liability limitation, governing law, entertainment/interpretive framing, age limits.]
