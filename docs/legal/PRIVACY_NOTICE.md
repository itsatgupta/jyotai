# AstroAtul privacy notice

> **Reviewed by the owner's lawyer, who raised no concerns** (owner's statement, 2026-12-11; written
> confirmation kept by the owner). **Changed since (NEXT-MATCHING-01, 2026-12-13):** a second person's birth details
> for "Match two charts" (sections "What we use" to "Who else receives it", and the version); and (NEXT-V150, 2026-12-28) "Download my
> horoscope (PDF)" ("Why we use it", "How long we keep it", "Your choices and rights" and the version); and (NEXT-V170, 2026-12-28) the links
> "Personal consultation" and "Send feedback" ("Links to WhatsApp and email" and the version); and (NEXT-VISITS, 2026-12-30) the count of visits ("Who else receives it" and the version); the app's
> short form also gained "What AstroAtul does not do", three points this notice already made; **all four flagged for the
> owner's lawyer** (`docs/legal/DATA_INVENTORY.md`, open points).
> Written by engineering from the code as it stands (`docs/legal/DATA_INVENTORY.md`), for India's
> Digital Personal Data Protection Act 2023. Bracketed items `[…]` are still for the owner to
> complete. The app shows a short form of this notice before the first chart and on the About page
> (`apps/web/src/lib/privacy.ts`); change both together.

## Who we are

AstroAtul is a Vedic astrology app operated by [owner / legal entity name, address]. Contact for
privacy questions and grievances: [name, email]. [Grievance officer / response time, as required.]

## What we use

- Your date, time and place of birth, with the place's coordinates and timezone.
- A name, if you choose to enter one.
- The questions you ask.
- If you use "Match two charts": the other person's date, time and place of birth (with the place's coordinates
  and timezone) and a name, if you choose to enter one, and any question you ask beside the match. You may enter
  another person's details only with their permission; the app asks you to confirm this before each match.

We do not ask for an account, email address, phone number or payment details.

## Why we use it

Only to calculate your birth chart, answer your questions and, when you ask for one, calculate a match between
two charts (the traditional Ashtakoot points and where Mars is placed; no verdict and no advice) or make your horoscope as a PDF. We do not sell your data, and we
do not use it for advertising or profiling.

## How long we keep it

- **In your browser:** your birth details, chart, answers and questions stay in the open page
  and are gone when you close or reload it. Your preferences (theme, the "provisional
  interpretations" setting and the record that you agreed to this notice) stay in your browser
  until you delete them.
- **For a match:** the other person's details stay only in the open "Match two charts" view and are gone when you
  leave that view, close or reload the page, or use "Delete my data". Our server calculates the match and returns
  it; it keeps nothing of it, not even in memory.
- **Your horoscope PDF:** made only when you press "Download my horoscope (PDF)", from your birth details, and sent
  only to your own browser. Our server makes it in memory and keeps no copy. The file you save holds your birth details
  and stays on your device until you delete it; "Delete my data" cannot reach it.
- **On our server:** we do not store your birth details or questions. Each request is
  calculated and answered, then discarded. To answer follow-up questions, the server keeps an
  open consultation's last answer and a pseudonymised (keyed) fingerprint of your birth details
  (never your question) in memory for 30 minutes from your last question. It is lost earlier if the server
  restarts, and deleted at once when you use "Delete my data".
- **Logs:** our server logs record the time, the page requested, the result and your IP
  address. They never contain your birth details or questions. [Log retention: Render plan,
  N days.]

## Who else receives it

- **Geoapify** (place search): the place name you type (yours, or the other person's for a match), so it can find
  the coordinates. Not
  your date or time of birth, name or questions. [Geoapify terms / location of processing.]
- **Render** (our server host) and **Vercel** (hosts the web page) process requests on our
  behalf and keep standard request logs (time, page, IP address). [Processing terms; location.]
- **No language-model provider** receives your data: the AI writing layer is switched off.
  [If it is turned on later, this notice must be updated first.]
- [NOT IN USE: applies only if the Astrologer's view is turned on for visitors, and is not shown
  in the app while it is off (NEXT-ASTRO-VIEW-01, 2026-12-05: no chart value is sent):] **Anthropic** (the AI service that writes and checks the optional
  "Astrologer's view"): the fixed explanation texts of your answer with every value from your
  chart (your rising sign, house signs and lords, where planets are placed, your nakshatra, your
  Dasha periods and every date) replaced by a placeholder, and the rule texts your answer shows,
  which can reveal which chart placements apply. No birth details (no date, time or place of
  birth, no name), no value from your chart and never your question; AstroAtul fills in your chart's
  values itself after the text has been checked. Sent only when the Astrologer's view is on for
  you. [Anthropic's retention, training-use and processing terms; location of processing and
  cross-border transfer. Whether rule texts that reveal which placements apply count as personal
  data. The view is off for visitors: when it is turned on, this line replaces the line above
  and the app asks every browser to agree again.]

No one else receives your data. We count how many times the site is opened, as one total number kept
by Abacus, a public counting service; it holds nothing about who opened it, and Abacus is sent nothing about you.
We use no other analytics, no advertising or tracking tools and no cookies.

## Links to WhatsApp and email

"Personal consultation" and "Send feedback", where they are shown, open WhatsApp or your email app on your own
device with a short message, which you can change before you send it. The message names the app; the feedback one
also gives the app's version, the page and the language. We put no birth details, name or question in it, send
nothing ourselves and keep nothing. What you send goes to AstroAtul's owner through WhatsApp or your email provider,
under their own terms; the owner then sees your phone number or email address and whatever you wrote. Personal
consultations are arranged directly and are not part of the app. [How long the owner keeps such messages.]

## Your choices and rights

- **Consent:** we ask before your first chart. You can withdraw at any time with "Delete my
  data"; you will be asked again before a new chart.
- **Delete my data** (About page and page footer): removes everything AstroAtul holds in your
  browser and asks our server to delete your open consultations at once. It cannot delete
  copies that providers keep under their own policies (logs, Geoapify).
- [Access, correction, grievance and nomination rights under the DPDP Act, and how to use them.]

## Children

[Position on users under 18 and verifiable parental consent (DPDP Act s.9).]

## Changes

If this notice changes in a way that matters, the app asks for your agreement again.

Version: privacy-notice-draft-2026-12-30 (NEXT-VISITS: the count of visits, one total with nothing about the visitor; every browser is asked to agree again once; flagged for the owner's lawyer). Before it: privacy-notice-draft-2026-12-28b (NEXT-V170: the links to WhatsApp and email, which open on the reader's own device and store nothing; every browser is asked to agree again once; flagged for the owner's lawyer). Earlier: privacy-notice-draft-2026-12-28 (NEXT-V150: the horoscope PDF, made on request and sent only to the reader's own browser; every browser is asked to agree again once; flagged for the owner's lawyer), privacy-notice-draft-2026-12-13 (NEXT-MATCHING-01: a second person's birth details for "Match two charts"; every browser is asked to agree again once; flagged for the owner's lawyer), privacy-notice-draft-2026-11-29b (NEXT-EXPLAIN-01: keyed-fingerprint wording) and privacy-notice-draft-2026-11-29.
