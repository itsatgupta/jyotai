// NEXT-ADCLIPS. Short vertical screen clips of the live site, for social posts.
//   node scripts/adclips/record.mjs [--only 1,4] [--out DIR] [--base URL]
// Needs apps/web's node_modules (Playwright), ffmpeg and ffprobe; CHROME_PATH picks the browser.
//
// What is shown is what the site says: nothing is mocked, and no text is laid over it. The script
// adds one thing to the picture, a ring where a finger would tap. Waiting for the network is cut
// out (a plain cut), and the run fails if a loading text is left in a clip.
// The birth is invented. Contact links (consultation, feedback) are never tapped, and WhatsApp
// and mail addresses are blocked. No preview token is sent, so no language model is called.
import { spawn, spawnSync } from "node:child_process";
import { mkdirSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const { chromium } = createRequire(path.join(here, "../../apps/web/package.json"))("playwright");
const option = (name, fallback) => { const at = process.argv.indexOf(`--${name}`); return at < 0 ? fallback : process.argv[at + 1]; };
const BASE = option("base", "https://astroatul.com/");
const API = option("api", "https://jyotai-api-2x0m.onrender.com");
const OUT = path.resolve(option("out", path.join(here, "out")));
const ONLY = option("only", "")?.split(",").filter(Boolean).map(Number);

// 405 x 720 CSS pixels at 8/3 is 1080 x 1920 exactly: the browser draws the text at the size of the
// video, so nothing is scaled up.
const VIEW = { width: 405, height: 720 };
const SIZE = { width: 1080, height: 1920 };
const FPS = 30;
const LENGTH = { min: 8, max: 20 };

/** Invented; no real person's. The name says so on screen. */
const BIRTH = { name: "Sample", date: "1994-08-17", time: "10:25", place: "Jaipur", label: "Jaipur, Rajasthan, India" };
/** Never to be seen in a clip: a line that contradicts the readings above it, or "धनवान् (धनवान्)". */
const NO_READING = ["No approved reading is available for this area yet", "इस क्षेत्र के लिए अभी कोई स्वीकृत पाठ उपलब्ध नहीं है"];
const IN_SHORT = /^(In short|संक्षेप में)$/;
const REPEATED_BRACKET = /(?<![\p{L}\p{M}\p{N}])([\p{L}\p{M}\p{N}]+)\s*\(\s*\1\s*\)/gu;

const sleep = (ms) => new Promise((resolve) => { setTimeout(resolve, ms); });

/** The free server sleeps; the first call may take a minute. Asked gently: fast polling is refused. */
async function warmUp() {
  for (let attempt = 1; attempt <= 6; attempt += 1) {
    const started = Date.now();
    try {
      const reply = await fetch(`${API}/health`, { signal: AbortSignal.timeout(100_000) });
      if (reply.ok) { console.log(`backend awake in ${Date.now() - started} ms: ${(await reply.text()).trim()}`); return; }
      console.log(`backend ${reply.status}, waiting`);
    } catch (error) { console.log(`backend: ${error.message}, waiting`); }
    await sleep(25_000);
  }
  throw new Error("the backend did not wake up");
}

/** Runs in the page: the tap ring, eased scrolling, and a log of when a loading text is in view. */
function pageTools() {
  const BUSY = ".section-status:not(.error), .field-status, .astro-view-pending, [aria-busy=true]";
  window.adclips = {
    busy: [],
    noReading: [],
    /** Whether anything on the page, in view or not, is still being fetched. */
    loading: () => [...document.querySelectorAll(BUSY)].some((item) => item.getBoundingClientRect().height > 0),
    ring(x, y) {
      const ring = document.createElement("div");
      ring.style.cssText = `position:fixed;left:${x - 24}px;top:${y - 24}px;width:48px;height:48px;border-radius:50%;pointer-events:none;z-index:2147483647;background:rgba(192,86,20,.32);border:2.5px solid rgba(255,255,255,.95);box-shadow:0 0 0 2px rgba(150,60,10,.75),0 3px 12px rgba(0,0,0,.35)`;
      document.documentElement.append(ring);
      ring.animate([{ transform: "scale(1.5)", opacity: 0 }, { transform: "scale(1)", opacity: 1, offset: 0.3 }, { transform: "scale(.8)", opacity: 1, offset: 0.55 }, { transform: "scale(1.7)", opacity: 0 }], { duration: 900, easing: "ease-in-out" }).onfinish = () => ring.remove();
    },
    scrollTo(top, ms) {
      const from = window.scrollY;
      const to = Math.max(0, Math.min(top, document.documentElement.scrollHeight - window.innerHeight));
      return new Promise((resolve) => {
        const began = performance.now();
        const step = (now) => {
          const part = Math.min(1, Math.max(0, (now - began) / ms));
          const eased = part < 0.5 ? 2 * part * part : 1 - (-2 * part + 2) ** 2 / 2;
          window.scrollTo({ top: from + (to - from) * eased, behavior: "instant" });
          if (part < 1) requestAnimationFrame(step); else resolve();
        };
        requestAnimationFrame(step);
      });
    },
  };
  const watch = () => {
    for (const item of document.querySelectorAll(BUSY)) {
      const box = item.getBoundingClientRect();
      if (box.height && box.bottom > 0 && box.top < window.innerHeight) { window.adclips.busy.push([Date.now(), (item.innerText || item.className).slice(0, 60)]); break; }
    }
    // The chart page has a card for each area; one without a reading may say so, but not in a clip.
    for (const item of document.querySelectorAll(".insight-card:not(.insight-match, .insight-readings)")) {
      const box = item.getBoundingClientRect();
      if (box.bottom > 0 && box.top < window.innerHeight) { window.adclips.noReading.push(Date.now()); break; }
    }
    requestAnimationFrame(watch);
  };
  requestAnimationFrame(watch);
}

class Studio {
  static async open(browser, language) {
    const context = await browser.newContext({ viewport: VIEW, deviceScaleFactor: SIZE.width / VIEW.width, isMobile: true, hasTouch: true, locale: "en-GB", timezoneId: "Asia/Kolkata" });
    await context.addInitScript(pageTools);
    await context.addInitScript((chosen) => { localStorage.setItem("jyotai-theme", "light"); localStorage.setItem("jyotai-language", chosen); }, language);
    await context.route(/^https?:\/\/(wa\.me|[^/]*whatsapp\.com)\//, (route) => route.abort());
    const studio = new Studio();
    studio.page = await context.newPage();
    studio.context = context;
    studio.problems = [];
    studio.calls = [];
    studio.frames = [];
    studio.kept = [];
    studio.glides = [];
    const { page } = studio;
    page.on("console", (message) => { if (message.type() === "error") studio.problems.push(`console: ${message.text().slice(0, 200)}`); });
    page.on("pageerror", (error) => studio.problems.push(`page: ${error.message.slice(0, 200)}`));
    page.on("response", (response) => {
      const url = new URL(response.url());
      if (!url.pathname.startsWith("/api/")) return;
      studio.calls.push(`${response.status()} ${url.pathname}`);
      if (response.status() >= 400) studio.problems.push(`${response.status()} ${url.pathname}`);
      if (url.pathname === "/api/v1/consultation") response.text().then((body) => { studio.models = [...new Set([...body.matchAll(/"model_id":\s*("[^"]*"|null)/g)].map(([, id]) => id))]; }).catch(() => undefined);
    });
    await page.goto(BASE, { waitUntil: "networkidle" });
    await page.evaluate(() => document.fonts.ready);
    studio.cdp = await context.newCDPSession(page);
    studio.cdp.on("Page.screencastFrame", ({ data, metadata, sessionId }) => {
      studio.frames.push({ at: metadata.timestamp * 1000, data: Buffer.from(data, "base64") });
      studio.cdp.send("Page.screencastFrameAck", { sessionId }).catch(() => undefined);
    });
    return studio;
  }

  /** Start or go on recording: what happens between ``cut`` and ``roll`` is not in the clip. */
  async roll() {
    if (!this.casting) { this.casting = true; await this.cdp.send("Page.startScreencast", { format: "jpeg", quality: 96, maxWidth: SIZE.width, maxHeight: SIZE.height, everyNthFrame: 1 }); }
    await sleep(350);
    this.kept.push({ from: Date.now() });
  }
  cut() { this.kept.at(-1).to = Date.now(); }
  /** Take the clip's still frame here (from the finished file). */
  still() { this.stillAt = Date.now(); }
  hold(ms) { return this.page.waitForTimeout(ms); }

  /** Scroll until ``target`` stands ``offset`` CSS pixels below the top of the screen. */
  async glide(target, { offset = 90, ms = 1400 } = {}) {
    const top = await target.evaluate((item) => item.getBoundingClientRect().top + window.scrollY);
    const from = Date.now();
    await this.page.evaluate(([to, time]) => window.adclips.scrollTo(to, time), [top - offset, ms]);
    if (ms > 100) this.glides.push([from + ms * 0.2, from + ms * 0.8]);
  }

  async tap(target, { then = 250 } = {}) {
    const href = await target.evaluate((item) => item.closest("a")?.getAttribute("href") ?? "");
    if (href && !href.startsWith("#")) throw new Error(`will not tap a link that leaves the page: ${href.slice(0, 12)}`);
    const box = await target.boundingBox();
    const [x, y] = [box.x + Math.min(box.width / 2, 150), box.y + box.height / 2];
    if (y < 0 || y > VIEW.height) throw new Error("tap outside the screen");
    await this.page.evaluate(([left, top]) => window.adclips.ring(left, top), [x, y]);
    await sleep(450);
    await this.page.touchscreen.tap(x, y);
    await sleep(then);
  }

  /** The ring alone, where the tap itself is not to be seen (its result comes after a cut). */
  async ringOn(target) {
    const box = await target.boundingBox();
    await this.page.evaluate(([x, y]) => window.adclips.ring(x, y), [box.x + Math.min(box.width / 2, 150), box.y + box.height / 2]);
    await sleep(450);
  }

  type(text, delay = 55) { return this.page.keyboard.type(text, { delay }); }

  /** The suggestion with the expected label, wherever it stands in the list. */
  async placeOption() {
    const options = this.page.locator(".location-results button");
    await options.first().waitFor({ timeout: 30_000 });
    const labels = await options.locator("span").allInnerTexts();
    const at = labels.indexOf(BIRTH.label);
    if (at < 0) throw new Error(`"${BIRTH.label}" is not offered: ${labels.join(" | ")}`);
    if (at > 0) this.problems.push(`"${BIRTH.label}" is number ${at + 1} in the list`);
    return options.nth(at);
  }

  /** The place that was picked is the one shown, and picking it opened nothing. */
  async checkPlace() {
    const chosen = await this.page.locator("#birth-profile .location-confirmation").innerText();
    const zone = await this.page.locator("#birth-profile .advanced-grid input").first().inputValue();
    if (!chosen.endsWith(BIRTH.label) || zone !== "Asia/Kolkata") throw new Error(`wrong place: ${chosen}, ${zone}`);
    if (await this.page.locator("#birth-profile .advanced-details").evaluate((item) => item.open)) this.problems.push("Advanced location details is open");
    this.place = `${chosen} (${zone})`;
  }

  /** What the page says at the end of the clip, folded parts left out. */
  async checkText() {
    const text = await this.page.locator("body").innerText();
    const answers = (await this.page.locator(".consultation-turn").allInnerTexts()).join("\n");
    for (const line of NO_READING) if (answers.includes(line)) this.problems.push(`in the answer: ${line}`);
    const seen = await this.page.evaluate(() => window.adclips.noReading);
    if (seen.some((at) => this.kept.some(({ from, to }) => at > from && at < to))) this.problems.push("a card without a reading is in the clip");
    const repeated = [...new Set([...text.matchAll(REPEATED_BRACKET)].map(([all]) => all))];
    if (repeated.length) this.problems.push(`repeated bracket: ${repeated.join(" | ")}`);
  }

  /** The invented birth, entered without recording. */
  async makeChart() {
    const { page } = this;
    await page.locator("#birth-profile button.primary").click();
    const inputs = page.locator("#birth-profile .consumer-grid input");
    await inputs.nth(0).fill(BIRTH.name);
    await inputs.nth(1).fill(BIRTH.date);
    await inputs.nth(2).fill(BIRTH.time);
    await inputs.nth(3).pressSequentially(BIRTH.place, { delay: 40 });
    await (await this.placeOption()).click();
    await this.checkPlace();
    await page.locator("#birth-profile button[type=submit]").click();
    await page.locator("#profile-heading").waitFor({ timeout: 90_000 });
    // A late part ("In short") would push the page down in the clip: wait for a full second of rest.
    for (let quiet = 0, tries = 0; quiet < 10; tries += 1) {
      if (tries > 600) throw new Error("the chart page is still loading");
      quiet = await page.evaluate(() => window.adclips.loading()) ? 0 : quiet + 1;
      await sleep(100);
    }
    await page.locator("#dashboard").getByText(IN_SHORT, { exact: true }).first().waitFor({ timeout: 30_000 });
    await page.mouse.move(0, 0); // no control left looking hovered
    await sleep(800);
  }

  async openConsultation() {
    await this.page.evaluate(() => { location.hash = "#ask-jyotishai"; });
    await this.page.locator("#question").waitFor();
    await this.page.evaluate(() => window.scrollTo({ top: 0, behavior: "instant" }));
    await sleep(600);
  }

  /** Type and send a question on camera, cut the wait, and come back at the app's own answer. */
  async ask(question) {
    const { page } = this;
    const box = page.locator("#question");
    // The form is sticky, so its own place is read from what stands before it.
    await box.evaluate((item) => { const form = item.closest("form"); window.scrollTo({ top: form.previousElementSibling.getBoundingClientRect().bottom + window.scrollY + form.offsetHeight + 12 - window.innerHeight, behavior: "instant" }); });
    await this.roll();
    await this.hold(600);
    await this.tap(box);
    await this.type(question, 45);
    await this.hold(450);
    const send = page.locator(".question-form-footer button");
    const reply = page.waitForResponse((response) => response.url().endsWith("/api/v1/consultation"), { timeout: 90_000 });
    await this.ringOn(send);
    await sleep(200);
    this.cut();
    await send.tap();
    await reply;
    const turn = page.locator(".consultation-turn").last();
    await turn.locator(".voice").waitFor({ timeout: 30_000 });
    await page.waitForLoadState("networkidle");
    await page.evaluate(() => document.activeElement?.blur());
    await sleep(900);
    // While an answer is read the follow-up box is one line at the foot of the screen.
    const form = page.locator("form.question-form");
    const { height } = await form.boundingBox();
    if (height > 70 || !(await form.evaluate((item) => item.classList.contains("is-compact")))) this.problems.push(`the follow-up box is ${Math.round(height)} px high, not one line`);
    await this.page.evaluate((top) => window.scrollTo({ top, behavior: "instant" }), await turn.evaluate((item) => item.getBoundingClientRect().top + window.scrollY - 90));
    await sleep(300);
    await this.roll();
    return turn;
  }

  /** Write the kept stretches as one H.264 file, a frame every 1/30 s. */
  async save(name) {
    this.cut();
    await sleep(200);
    await this.cdp.send("Page.stopScreencast");
    await this.checkText();
    const busy = await this.page.evaluate(() => window.adclips.busy);
    const frames = this.frames.sort((a, b) => a.at - b.at);
    const picks = [];
    let index = 0;
    for (const { from, to } of this.kept) {
      for (let at = from; at < to; at += 1000 / FPS) {
        while (index + 1 < frames.length && frames[index + 1].at <= at) index += 1;
        picks.push(frames[index]);
      }
    }
    const waits = busy.filter(([at]) => this.kept.some(({ from, to }) => at > from && at < to)).map(([, text]) => text);
    if (waits.length) this.problems.push(`loading text in the clip: ${[...new Set(waits)].join(" | ")}`);
    // Scrolling must be smooth: no frame of a scroll's middle may stand longer than 0.1 s.
    let longest = 0;
    for (const [from, to] of this.glides) {
      const during = [from, ...frames.map(({ at }) => at).filter((at) => at > from && at < to), to];
      for (let i = 1; i < during.length; i += 1) longest = Math.max(longest, during[i] - during[i - 1]);
    }
    this.longestScrollFrame = Math.round(longest);
    if (longest > 100) this.problems.push(`scrolling stood still for ${Math.round(longest)} ms`);
    const file = path.join(OUT, `${name}.mp4`);
    const encoder = spawn("ffmpeg", ["-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", String(FPS), "-i", "-",
      "-vf", `scale=${SIZE.width}:${SIZE.height}:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p`,
      "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high", "-level", "4.2", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-movflags", "+faststart", "-an", file], { stdio: ["pipe", "inherit", "inherit"] });
    const done = new Promise((resolve, reject) => { encoder.on("close", (code) => (code ? reject(new Error(`ffmpeg ${code}`)) : resolve())); encoder.on("error", reject); });
    for (const { data } of picks) if (!encoder.stdin.write(data)) await new Promise((resolve) => { encoder.stdin.once("drain", resolve); });
    encoder.stdin.end();
    await done;
    const before = this.kept.reduce((sum, { from, to }) => sum + Math.max(0, Math.min(to, this.stillAt) - from), 0) / 1000;
    spawnSync("ffmpeg", ["-v", "error", "-y", "-ss", before.toFixed(2), "-i", file, "-frames:v", "1", file.replace(/mp4$/, "png")], { stdio: "inherit" });
    // The contact sheet: a frame each second, to look the whole clip over at once.
    spawnSync("ffmpeg", ["-v", "error", "-y", "-i", file, "-vf", "fps=1,scale=360:-1,tile=5x4:padding=8:color=white", "-frames:v", "1", file.replace(/\.mp4$/, "-sheet.png")], { stdio: "inherit" });
    await this.context.close();
    return this.check(name, file, picks);
  }

  check(name, file, picks) {
    const probe = JSON.parse(spawnSync("ffprobe", ["-v", "error", "-select_streams", "v", "-show_entries", "stream=codec_name,width,height,avg_frame_rate:format=duration,size", "-of", "json", file]).stdout);
    const [stream] = probe.streams;
    const seconds = Number(probe.format.duration);
    // The size of the frames as the browser sent them (JPEG start-of-frame marker).
    const { data } = picks[0];
    let at = 2;
    while (data[at + 1] < 0xc0 || data[at + 1] > 0xc3) at += 2 + data.readUInt16BE(at + 2);
    const source = `${data.readUInt16BE(at + 7)}x${data.readUInt16BE(at + 5)}`;
    if (stream.codec_name !== "h264" || stream.width !== SIZE.width || stream.height !== SIZE.height) this.problems.push(`wrong format: ${JSON.stringify(stream)}`);
    if (source !== `${SIZE.width}x${SIZE.height}`) this.problems.push(`frames came as ${source}, so the text was scaled`);
    if (seconds < LENGTH.min || seconds > LENGTH.max) this.problems.push(`length ${seconds.toFixed(1)} s is outside ${LENGTH.min} to ${LENGTH.max} s`);
    return { name, file, seconds: Number(seconds.toFixed(1)), megabytes: Number((probe.format.size / 1e6).toFixed(1)), source, distinctFrames: new Set(picks).size, frames: picks.length, cuts: this.kept.length - 1, longestScrollFrameMs: this.longestScrollFrame, place: this.place, models: this.models, calls: [...new Set(this.calls)], problems: this.problems };
  }
}

const CLIPS = [
  { name: "1-landing-to-birth-details", language: "en", async run(studio) {
    const { page } = studio;
    await studio.roll();
    await studio.hold(1500);
    await studio.glide(page.locator(".hero-cta a"), { offset: 120, ms: 1200 });
    await studio.hold(1000);
    await studio.tap(page.locator(".hero-cta a"), { then: 1500 });
    await studio.glide(page.locator("#birth-profile button.primary"), { offset: 520, ms: 1500 });
    await studio.hold(300);
    // The notice gives way to the shorter form, which moves the page: cut to the form's start.
    await studio.ringOn(page.locator("#birth-profile button.primary"));
    studio.cut();
    await page.locator("#birth-profile button.primary").tap();
    const inputs = page.locator("#birth-profile .consumer-grid input");
    await inputs.nth(0).waitFor();
    await studio.glide(inputs.nth(0), { offset: 150, ms: 1 });
    await studio.roll();
    await studio.hold(400);
    await studio.tap(inputs.nth(0), { then: 50 });
    await studio.type(BIRTH.name, 70);
    // On a phone the date and time come from the phone's own picker, which sets the whole value.
    for (const [at, value] of [[1, BIRTH.date], [2, BIRTH.time]]) {
      await studio.ringOn(inputs.nth(at));
      await inputs.nth(at).fill(value);
      await studio.hold(450);
    }
    await studio.glide(inputs.nth(3), { offset: 230, ms: 600 });
    await studio.tap(inputs.nth(3), { then: 50 });
    await studio.type(BIRTH.place, 70);
    studio.cut();
    const option = await studio.placeOption();
    await studio.roll();
    await studio.hold(500);
    await studio.tap(option, { then: 900 });
    await studio.checkPlace();
    studio.still();
    await studio.hold(1500);
  } },
  { name: "2-chart-with-degrees", language: "en", async run(studio) {
    const { page } = studio;
    await studio.makeChart();
    await page.locator("#dashboard").evaluate((item) => window.scrollTo({ top: item.getBoundingClientRect().top + window.scrollY - 16, behavior: "instant" }));
    await studio.roll();
    await studio.hold(1500);
    await studio.glide(page.locator(".kundli-card").first(), { offset: 90, ms: 1700 });
    await studio.hold(2300);
    await studio.glide(page.locator("#planets"), { offset: 90, ms: 1900 });
    await studio.hold(700);
    await studio.glide(page.locator(".planet-grid .planet-card").nth(1), { offset: 90, ms: 1300 });
    await studio.hold(1200);
    studio.still();
    await studio.hold(1600);
    await studio.tap(page.locator(".planet-grid .planet-card").nth(2), { then: 700 });
    await studio.glide(page.locator(".insight-panel").first(), { offset: 140, ms: 1700 });
    await studio.hold(2300);
  } },
  { name: "3-career-question", language: "en", async run(studio) {
    await studio.makeChart();
    await studio.openConsultation();
    const turn = await studio.ask("How will my career be?");
    await studio.hold(3200);
    await studio.glide(turn.locator(".voice p").nth(1), { offset: 100, ms: 1500 });
    studio.still();
    await studio.hold(4000);
    await studio.glide(turn.locator(".voice p[data-kind=timing]").first(), { offset: 100, ms: 1500 });
    await studio.hold(4000);
  } },
  { name: "4-family-question-with-evidence", language: "en", run: (studio) => evidence(studio, "How will my family life be?") },
  { name: "5-family-question-in-hindi", language: "hi", run: (studio) => evidence(studio, "मेरा पारिवारिक जीवन कैसा रहेगा?") },
];

/** A question, the start of its answer, then the readings and placements it rests on. */
async function evidence(studio, question) {
  await studio.makeChart();
  await studio.openConsultation();
  const turn = await studio.ask(question);
  await studio.hold(3400);
  const behind = turn.locator(".voice-behind > summary");
  await studio.glide(behind, { offset: 260, ms: 2500 });
  await studio.hold(300);
  await studio.tap(behind, { then: 500 });
  const readings = turn.locator(".voice-behind [data-reading], .voice-behind [data-topic=reading]");
  await studio.glide(await readings.count() ? readings.first() : behind, { offset: 150, ms: 1500 });
  await studio.hold(1500);
  studio.still();
  await studio.hold(3700);
}

mkdirSync(OUT, { recursive: true });
await warmUp();
const browser = await chromium.launch({
  executablePath: process.env.CHROME_PATH,
  // The screencast ignores the density a page emulates; this one makes its frames 1080 x 1920.
  args: [`--force-device-scale-factor=${SIZE.width / VIEW.width}`, "--hide-scrollbars"],
});
const results = [];
for (const [index, clip] of CLIPS.entries()) {
  if (ONLY.length && !ONLY.includes(index + 1)) continue;
  try {
    const studio = await Studio.open(browser, clip.language);
    await clip.run(studio);
    results.push(await studio.save(clip.name));
  } catch (error) { results.push({ name: clip.name, problems: [String(error.message).split("\n")[0]] }); }
  const line = results.at(-1);
  console.log(`${line.problems.length ? "FAIL" : "PASS"} ${JSON.stringify(line)}`);
  writeFileSync(path.join(OUT, `${clip.name}.json`), `${JSON.stringify(line, null, 2)}\n`);
}
await browser.close();
process.exit(results.some((result) => result.problems.length) ? 1 : 0);
