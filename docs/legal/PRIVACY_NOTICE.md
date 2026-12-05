# JyotAI privacy notice

> **DRAFT for legal review (2026-11-29, NEXT-LAUNCH-02; fingerprint wording NEXT-EXPLAIN-01; explainer provider line NEXT-EXPLAIN-02, narrowed NEXT-EXPLAIN-03; Astrologer's view line NEXT-ASTRO-VIEW-01, narrowed 2026-12-05). Not legal advice and not yet in force.**
> Written by engineering from the code as it stands (`docs/legal/DATA_INVENTORY.md`) for the
> owner's lawyer to check against India's Digital Personal Data Protection Act 2023. Bracketed
> items `[…]` are for the owner and lawyer to complete. The app shows a short form of this
> notice before the first chart and on the About page (`apps/web/src/lib/privacy.ts`); change
> both together.

## Who we are

JyotAI is a Vedic astrology app operated by [owner / legal entity name, address]. Contact for
privacy questions and grievances: [name, email]. [Grievance officer / response time, as required.]

## What we use

- Your date, time and place of birth, with the place's coordinates and timezone.
- A name, if you choose to enter one.
- The questions you ask.

We do not ask for an account, email address, phone number or payment details.

## Why we use it

Only to calculate your birth chart and answer your questions. We do not sell your data, and we
do not use it for advertising or profiling.

## How long we keep it

- **In your browser:** your birth details, chart, answers and questions stay in the open page
  and are gone when you close or reload it. Your preferences (theme, the "provisional
  interpretations" setting and the record that you agreed to this notice) stay in your browser
  until you delete them.
- **On our server:** we do not store your birth details or questions. Each request is
  calculated and answered, then discarded. To answer follow-up questions, the server keeps an
  open consultation's last answer and a pseudonymised (keyed) fingerprint of your birth details
  (never your question) in memory for 30 minutes from your last question. It is lost earlier if the server
  restarts, and deleted at once when you use "Delete my data".
- **Logs:** our server logs record the time, the page requested, the result and your IP
  address. They never contain your birth details or questions. [Log retention: Render plan,
  N days.]

## Who else receives it

- **Geoapify** (place search): the place name you type, so it can find the coordinates. Not
  your date or time of birth, name or questions. [Geoapify terms / location of processing.]
- **Render** (our server host) and **Vercel** (hosts the web page) process requests on our
  behalf and keep standard request logs (time, page, IP address). [Processing terms; location.]
- **No language-model provider** receives your data: the AI writing layer is switched off.
  [If it is turned on later, this notice must be updated first.]
- [DRAFT, FOR THE LAWYER (NEXT-ASTRO-VIEW-01, 2026-12-05; replaces the NEXT-EXPLAIN-02/03 line;
  narrowed the same day: no chart value is sent), not shown in the app while the Astrologer's
  view is off for visitors:] **Anthropic** (the AI service that writes and checks the optional
  "Astrologer's view"): the fixed explanation texts of your answer with every value from your
  chart (your rising sign, house signs and lords, where planets are placed, your nakshatra, your
  Dasha periods and every date) replaced by a placeholder, and the rule texts your answer shows,
  which can reveal which chart placements apply. No birth details (no date, time or place of
  birth, no name), no value from your chart and never your question; JyotAI fills in your chart's
  values itself after the text has been checked. Sent only when the Astrologer's view is on for
  you. [Anthropic's retention, training-use and processing terms; location of processing and
  cross-border transfer. Whether rule texts that reveal which placements apply count as personal
  data. The view is off for visitors: when it is turned on, this line replaces the line above
  and the app asks every browser to agree again.]

No one else receives your data. We use no analytics, advertising or tracking tools and no
cookies.

## Your choices and rights

- **Consent:** we ask before your first chart. You can withdraw at any time with "Delete my
  data"; you will be asked again before a new chart.
- **Delete my data** (About page and page footer): removes everything JyotAI holds in your
  browser and asks our server to delete your open consultations at once. It cannot delete
  copies that providers keep under their own policies (logs, Geoapify).
- [Access, correction, grievance and nomination rights under the DPDP Act, and how to use them.]

## Children

[Position on users under 18 and verifiable parental consent (DPDP Act s.9).]

## Changes

If this notice changes in a way that matters, the app asks for your agreement again.

Version: privacy-notice-draft-2026-11-29b (NEXT-EXPLAIN-01: keyed-fingerprint wording; owner decision to ask every browser to agree again once; previous version privacy-notice-draft-2026-11-29).
