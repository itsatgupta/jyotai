// NEXT-GENERAL-APPROVAL. Usage: node scripts/visual/general-approval.mjs <outDir> [baseUrl]
// The readings under the reviewer's general approval, shown by default (provisional toggle off), at
// 390 px, light and dark: a Career year, a Marriage, a Wealth and a Property answer, the panel and
// the evidence of the Marriage one, and the About page's labels. Fails when an answer lacks the
// section, the label or the link to the About page, when a draft or held text shows, or when the
// page is wider than the viewport. Synthetic birth only (1970-03-24 10:00 UTC, 0°, 0°). Needs the
// API (PLAIN_WORDS_ENABLED=true) + the web app.
// NEXT-TIMING-FIX: the Career and Marriage panels show their commentaries after the walkthrough,
// each labelled. NEXT-PANEL-FIX: P1 (this chart's Saturn Mahadasha) is shown again beside P2, and
// the commentary on the 7th lord in the 12th (this chart) shows with the toggle off.
// NEXT-V11-REVIEWED: the readings are reviewed, with the date; the commentary on the 7th lord in
// the 12th is held. NEXT-V124: P1 is reviewed too, with its own date; no reading is left under the
// general approval's label.
import { chromium } from "playwright";
import { OWNER_LABEL, L, LANG, READING_LABEL, REVIEWED_LABEL, initLanguage, openReadings, openPanel, draftsSwitch } from "./lang.mjs";

// NEXT-HINDI-02: AUDIT_LANG=hi runs this check in Hindi (the page starts in हिंदी, controls are
// found by their Hindi labels and the Hindi run types its questions in Devanagari).
const X = (english, hindi) => (LANG === "hi" ? hindi : english);
import fs from "node:fs";

const out = process.argv[2];
const base = process.argv[3] ?? "http://127.0.0.1:5173/";
const LABEL = L("Approved by Pandit Shastri (general approval); itemised review after launch");
const P1_LABEL = `${REVIEWED_LABEL} · ${X("24 Dec 2026", "24 दिसंबर 2026")}`;
const SOURCE_HELD_NOTICE = X("The source verse is held for expert review; the full verse is in the final review pack.", "मूल श्लोक विशेषज्ञ समीक्षा के लिए रोका गया है; पूरा श्लोक अंतिम समीक्षा संग्रह में है।");
// The words that must not appear, in English and in the app's own Hindi of them: a held text
// (localization/texts_notices.py), and a review step still open (localization/texts_answers.py and
// lib/hindi.ts). "Asked to decide" and "not yet seen this wording" have no Hindi in the app, which
// leaves such a sentence in English on a Hindi page, so both languages look for both.
const HELD_TEXT = /held for (?:the )?expert review|विशेषज्ञ समीक्षा के लिए रोका गया/i;
const OPEN_STEP = /asked to decide\.|not yet seen this wording|under the general approval|सामान्य स्वीकृति के अंतर्गत|एक-एक करके समीक्षा नहीं/;
fs.mkdirSync(out, { recursive: true });

const field = (page, text) => page.locator("label", { has: page.locator(`xpath=./span[starts-with(normalize-space(.), "${text}") and (normalize-space(.) = "${text}" or substring-after(normalize-space(.), "${text}") = "${L("Optional")}" or substring-after(normalize-space(.), "${text}") = "*")]`) }).locator("input").first();
async function makeProfile(page) {
  { const agree = page.getByRole("button", { name: L("I agree, continue") }); if (await agree.count()) await agree.click(); }
  await field(page, L("Name")).fill("Synthetic Test");
  await field(page, L("Date of Birth")).fill("1970-03-24");
  await field(page, L("Time of Birth")).fill("10:00");
  await page.getByPlaceholder(L("Search city, town, or address")).fill("Test Location");
  await page.locator(".advanced-details summary").click();
  await field(page, L("Selected timezone")).fill("UTC");
  await field(page, L("Latitude")).fill("0");
  await field(page, L("Longitude")).fill("0");
  await field(page, L("As-of date")).fill("2026-12-11");
  await field(page, L("As-of time")).fill("00:00");
  await field(page, L("As-of timezone")).fill("UTC");
  await page.getByRole("button", { name: L("Create My Horoscope") }).click();
  await page.locator("#profile-heading").waitFor({ timeout: 30000 });
}
function check(condition, message) { if (!condition) throw new Error(message); }
async function noOverflow(page, where) {
  const [width, scroll] = await page.evaluate(() => [document.documentElement.clientWidth, document.documentElement.scrollWidth]);
  check(scroll <= width, `${where}: ${scroll} px wide in a ${width} px viewport`);
}

const questions = {
  career: X("How is my career in 2027?", "2027 में मेरा करियर कैसा है?"),
  marriage: X("What does my chart say about marriage?", "मेरी कुंडली विवाह के बारे में क्या कहती है?"),
  wealth: X("What does my chart say about wealth?", "मेरी कुंडली धन के बारे में क्या कहती है?"),
  property: X("What does my chart say about property?", "मेरी कुंडली संपत्ति के बारे में क्या कहती है?"),
};
const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH });
for (const theme of ["light", "dark"]) {
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, reducedMotion: "reduce" });
  await initLanguage(ctx);
  await ctx.addInitScript((t) => localStorage.setItem("jyotai-theme", t), theme);
  const page = await ctx.newPage();
  await page.goto(base);
  await page.waitForLoadState("networkidle");
  await makeProfile(page);
  await page.evaluate(() => { location.hash = "#ask-jyotishai"; });
  await page.addStyleTag({ content: ".question-form { visibility: hidden !important; }" });
  check(!(await (await draftsSwitch(page)).isOn()), "the toggle is on by default");
  for (const [area, question] of Object.entries(questions)) {
    const before = await page.locator(".general-approval-readings").count();
    await page.evaluate(() => { const form = document.querySelector(".question-form"); if (form) form.style.setProperty("visibility", "visible", "important"); });
    await page.locator("#question").fill(question);
    await page.locator("#question").press("Enter");
    const section = page.locator(".general-approval-readings").nth(before);
    await section.waitFor({ state: "attached", timeout: 30000 });
    await openReadings(page);
    await page.evaluate(() => { const form = document.querySelector(".question-form"); if (form) form.style.setProperty("visibility", "hidden", "important"); });
    await page.waitForTimeout(400);
    const text = await section.innerText();
    const own = page.locator(".detailed-answer").last().locator(".general-approval-readings");
    const labels = (await own.evaluateAll((sections) => sections.map((item) => item.querySelector(".provisional-badge")?.textContent ?? "")));
    check(labels.length === 1 && [READING_LABEL, P1_LABEL].includes(labels[0]), `${area}: labels ${labels.join()}`);
    check(!(await page.locator(".detailed-answer").last().innerText()).includes(LABEL), `${area}: the general approval's label shown`);
    check(await section.getByRole("link", { name: L("What the review labels mean") }).count() === 1, `${area}: no link to the labels`);
    check(!HELD_TEXT.test(text), `${area}: held text shown`);
    check(await page.locator(".provisional-interpretations").count() === 0, `${area}: a draft shown`);
    if (LANG === "hi" && process.env.DEBUG_TEXT) console.log(area, JSON.stringify(text.slice(0, 900)));
    if (area === "career") {
      const all = (await own.allInnerTexts()).join("\n");
      check(X(/Jupiter Antardasha \(secondary\) in the Saturn Mahadasha: 26 Aug 2026 to 8 Mar 2029/, /बृहस्पति अंतर्दशा \(गौण\)[^\n]*26 अगस्त 2026 से 8 मार्च 2029/).test(all), "career: no P2 period");
      check(X(/Saturn Mahadasha \(primary\)/, /शनि महादशा \(प्रमुख\)/).test(all) && X(/king's shelter/, /राजा/).test(all), "career: P1 not shown again");
      const p1 = own.locator(".provisional-item").filter({ hasText: X("king's shelter", "नृपाश्रय") });
      // NEXT-V125: P2 was approved with the packs, P1 individually: the note says which is which.
      check(X(/dated 23 Dec 2026 together, as a whole, and those dated 24 Dec 2026 individually/, /23 दिसंबर 2026 की तिथि वाले पाठों को एक साथ, समग्र रूप से, और 24 दिसंबर 2026 की तिथि वाले पाठों को अलग-अलग/).test(await own.locator(".provisional-note").innerText()), "career: the note does not say how each reading was approved");
      check(await p1.count() === 1 && await p1.locator(".provisional-badge").innerText() === P1_LABEL, "career: P1 without its label and date");
    }
    if (area === "career" || area === "marriage") {
      const answer = page.locator(".detailed-answer").last();
      await openPanel(answer.locator(".plain-words"));
      // NEXT-V150: a commentary listed in "What the texts say for your chart" is not said again in
      // the panel below it.
      const commentaries = answer.locator('.texts-say-item[data-kind="commentary"]');
      const repeated = answer.locator(".plain-words-commentary");
      const count = await commentaries.count();
      check(count >= 1 && count <= 12, `${area}: ${count} commentaries listed`);
      check(await repeated.count() === 0, `${area}: a commentary said again in the panel`);
      for (let index = 0; index < count; index += 1) { const text0 = await commentaries.nth(index).innerText(); check([REVIEWED_LABEL, OWNER_LABEL].some((label) => text0.includes(label)), `${area}: a commentary without its label`); }
      const topics = await answer.locator(".plain-words-paragraph").evaluateAll((nodes) => nodes.map((node) => node.getAttribute("data-topic")));
      check(topics.slice(0, 2).join() === "derivation,dasha", `${area}: the panel does not begin with the walkthrough (${topics.join()})`);
      // NEXT-V121: the Career chart's 10th lord is in the 12th; that rule's commentary is released.
      if (area === "career") check(await answer.locator('.texts-say-item[data-reading="career.natal.lord10_in_12"]').count() === 1, "career: the released 10th-lord-in-12th commentary is not shown");
      if (area === "marriage") {
        // NEXT-GENTLE-LIVE: this commentary is held; its gentler wording is shown, with the owner's label.
        const gentle = answer.locator('.texts-say-item[data-reading="marriage.natal.lord7_in_12"]');
        check(await gentle.count() === 1 && (await gentle.innerText()).includes(OWNER_LABEL), "marriage: the gentler 7th-lord-in-12th commentary without its label");
        check(!/touched by distance|time spent apart|अलग बिताया/.test(await gentle.innerText()), "marriage: the held wording shown");
      }
      await noOverflow(page, `${area} panel`);
      await answer.locator(".plain-words").screenshot({ path: `${out}/panel-${area}-${theme}.png` });
    }
    await noOverflow(page, area);
    await section.evaluate((element) => element.scrollIntoView({ block: "start" }));
    await section.screenshot({ path: `${out}/${area}-${theme}.png` });
    if (area === "career") {
      // NEXT-V125: P1's evidence says what he was asked and decided, in the page's language.
      const answer = page.locator(".detailed-answer").last();
      await answer.locator(".evidence-details > summary").first().click();
      const evidence = answer.locator(".provisional-justifications");
      const shown = await evidence.innerText();
      check(shown.includes(X("On 24 Dec 2026 he approved the reading as written, with the tenth-house lord.", "24 दिसंबर 2026 को उन्होंने यह पाठ, दसवें भाव के स्वामी के साथ, जैसा लिखा है वैसा ही स्वीकृत किया।")), "career: P1's evidence without the decision");
      check(!OPEN_STEP.test(shown), "career: a finished step still open in the evidence");
      // NEXT-V126: the owner's adoption with its date, and "Translation" on an approved reading.
      check(shown.includes(X("adopted_by: project owner (12 Dec 2026)", "अपनाया: एस्ट्रोअतुल के संचालक (12 दिसंबर 2026)")), "career: P1's evidence without the owner's adoption");
      const headings = await evidence.locator("dt").allTextContents();
      check(headings.includes(X("Translation", "अनुवाद")) && !headings.some((heading) => /Draft|मसौदा/.test(heading)), "career: an approved reading's translation called a draft");
      check(!/\(pending\)|\(लंबित\)/.test(shown), "career: an adoption still pending");
      // NEXT-V130: the method approved, and in Hindi the date of the readings' Hindi.
      // The Hindi page says it in Hindi, and does not also carry the English sentence.
      const methodApproved = { en: "on 25 Dec 2026 Pandit Shastri approved the method as currently implemented", hi: "25 दिसंबर 2026 को पंडित शास्त्री ने विधि को, जैसी वह अभी लागू है, स्वीकृत किया" };
      check(shown.includes(methodApproved[LANG]) && !shown.includes("not yet verified by the reviewer"), "career: P1's evidence without the approval of the method");
      check(!shown.includes(methodApproved[LANG === "hi" ? "en" : "hi"]), "career: the approval of the method in the other language");
      const noteText = (await page.locator("#ask-jyotishai .hindi-pending-note").allInnerTexts()).join(" ");
      check(X(noteText === "", noteText.includes("पंडित शास्त्री द्वारा समीक्षित · 25 दिसंबर 2026") && !noteText.includes("लंबित")), "career: the note on the readings' Hindi");
      await evidence.screenshot({ path: `${out}/evidence-career-${theme}.png` });
      await noOverflow(page, "career evidence");
    }
    if (area === "marriage") {
      const answer = page.locator(".detailed-answer").last();
      const paragraph = answer.locator('.plain-words-paragraph[data-topic="provisional"]');
      check(await paragraph.count() === 0 || (await paragraph.first().innerText()).includes(REVIEWED_LABEL), "marriage: the panel paragraph has no label");
      check((await answer.locator(".texts-say-item .provisional-badge").allTextContents()).every((label) => label.trim()), "marriage: a listed reading has no label");
      await answer.locator(".plain-words").screenshot({ path: `${out}/panel-${theme}.png` });
      await answer.locator(".evidence-details > summary").first().click();
      // NEXT-V122: this chart's three marriage verses name death or poverty: the notice is in their
      // place. NEXT-V123: on a Hindi page every notice of the evidence is in Hindi.
      const evidence = await answer.locator(".provisional-justifications").innerText();
      const notices = await answer.locator(".provisional-justifications .provisional-source-held").allInnerTexts();
      check(notices.length === 3 && notices.every((notice) => notice === SOURCE_HELD_NOTICE), `marriage: ${notices.length} held verses in the evidence`);
      check(!/मृत्यु|मरण|दरिद्र|निर्धन/.test(evidence), "marriage: a word of misfortune in the evidence");
      check(X(!evidence.includes("विशेषज्ञ समीक्षा"), !/held for expert review|kept for the expert review|is not shown|Not shown in the app/.test(evidence)), "marriage: an evidence notice in the other language");
      await answer.locator(".provisional-justifications").screenshot({ path: `${out}/evidence-${theme}.png` });
      await noOverflow(page, "evidence");
    }
  }
  await page.locator(".general-approval-readings").last().getByRole("link", { name: L("What the review labels mean") }).click();
  const labels = page.locator("#about-review-labels");
  await labels.waitFor();
  await page.waitForTimeout(500);
  const top = (await labels.boundingBox())?.y ?? -1;
  check(Math.abs(top) < 250, `the link does not scroll to the labels (top ${Math.round(top)})`);
  const about = await labels.innerText();
  for (const label of [REVIEWED_LABEL, OWNER_LABEL]) check(about.includes(label), `about: "${label}" not explained`);
  check(!about.includes(LABEL), "about: the general approval's label explained, which no item carries");
  // NEXT-V130: his review of the readings' Hindi, with its date.  NEXT-GENTLE-LIVE: what a gentler
  // wording is.  NEXT-V142: nothing on the page says that a review is pending.
  check(!/pending|लंबित/i.test(about), "about: a review said to be pending");
  check(X(/can leave out part of what the verse says/, /श्लोक की कोई बात छूट सकती है/).test(about), "about: not said that a gentler wording can leave out part of a verse");
  check(about.includes(X("25 Dec 2026", "25 दिसंबर 2026")) && about.includes(X("26 Dec 2026", "26 दिसंबर 2026")), "about: the dates of his Hindi review and of the owner's approval");
  await noOverflow(page, "about");
  await labels.screenshot({ path: `${out}/about-${theme}.png` });
  await ctx.close();
  console.log("PASS", theme);
}
await browser.close();
