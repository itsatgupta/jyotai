import { useEffect, useRef, useState } from "react";

import { BirthProfile } from "./components/BirthProfile";
import { GovernedInsights } from "./components/GovernedInsights";
import { QuestionAnalysis } from "./components/QuestionAnalysis";
import { Workspace } from "./components/Workspace";
import type { WorkspaceTab } from "./components/Workspace";
import { ApiError, api } from "./lib/api";
import { clearAstroViews } from "./lib/astroView";
import type { AnalysisResult, BirthInput, ConsultationMessage, Context } from "./lib/contracts";
import { DRAFT_ITEMS_AVAILABLE, readShowProvisional, writeShowProvisional } from "./lib/provisional";
import { DELETE_LABEL, DISCLAIMER_SHORT, clearLocalData, readConsent, writeConsent } from "./lib/privacy";
import { capturePreviewToken } from "./lib/preview";
import { readLanguage, setCurrentLanguage, signName, t, tf, writeLanguage } from "./lib/i18n";
import type { Language } from "./lib/i18n";
import { PreviewBadge } from "./components/PreviewBadge";
import { About } from "./components/About";
import { ConsultationNote, SiteLinks } from "./components/SiteLinks";
import { VisitCount } from "./components/VisitCount";
import { APP_VERSION, FREE_SERVICE, HOW_IT_IS_MADE, TAGLINE, WHAT_IT_OFFERS } from "./lib/site";
import type { PageName } from "./lib/site";
import type { DeleteOutcome } from "./components/About";
import { ConsentNotice } from "./components/ConsentNotice";
import { GlyphTile } from "./components/AstroGlyph";
import { HoroscopeDownload } from "./components/HoroscopeDownload";
import { OrbitArtwork } from "./components/OrbitArtwork";
import { WhatYouGet } from "./components/WhatYouGet";
import { Wordmark } from "./components/Wordmark";
import { MatchCharts } from "./components/MatchCharts";
import { Consultation } from "./components/Consultation";
import { TransitsSection } from "./components/Transits";
import { HouseLordsSection } from "./components/HouseLords";
import { YogasSection } from "./components/Yogas";

// The About page's sections a link can open directly (each is an element id there).
const ABOUT_SECTIONS: ReadonlySet<string> = new Set(["#about-your-data", "#about-review-labels"]);

export default function App() {
  const consultationGeneration = useRef(0);
  const [theme, setTheme] = useState<"light" | "dark">(() => {
    try { return window.localStorage.getItem("jyotai-theme") === "dark" ? "dark" : "light"; }
    catch { return "light"; }
  });
  // NEXT-HINDI-01: English / हिंदी, per browser; set for this render before any child reads it.
  const [language, setLanguage] = useState<Language>(() => readLanguage());
  setCurrentLanguage(language);
  // NEXT-PROVISIONAL-01: "Show provisional interpretations (beta)", off by default, per browser.
  const [showProvisional, setShowProvisional] = useState(() => readShowProvisional());
  // NEXT-POLISH: without drafts there is no switch, and an earlier "on" asks for nothing.
  const showDrafts = showProvisional && DRAFT_ITEMS_AVAILABLE > 0;
  // NEXT-EXPLAIN-PREVIEW: the owner's preview of "In plain words" (opened once with
  // ?preview=<token>; the token is then sent only as a header, see lib/preview.ts).
  const [previewActive, setPreviewActive] = useState(() => capturePreviewToken());
  const [context, setContext] = useState<Context | null>(null);
  const [birth, setBirth] = useState<BirthInput | null>(null);
  const [asOf, setAsOf] = useState("");
  const [analysis, setAnalysis] = useState<AnalysisResult | null>(null);
  const [workspaceTab, setWorkspaceTab] = useState<WorkspaceTab>("Overview");
  const [consultationView, setConsultationView] = useState(() => window.location.hash === "#ask-jyotishai");
  // NEXT-MATCHING-01: "Match two charts" (#match-charts), once the reader's own chart exists. The
  // view is mounted only while open: leaving it, or "Delete my data", clears the other person's
  // details and the match.
  const [matchView, setMatchView] = useState(() => window.location.hash === MATCH_HASH);
  // NEXT-LAUNCH-02: the About page (#about and its sections), consent before the first
  // chart, and every consultation id this page was issued (for "Delete my data").
  const [aboutView, setAboutView] = useState(() => isAboutHash(window.location.hash));
  const [consented, setConsented] = useState(() => readConsent());
  const [deletions, setDeletions] = useState(0);
  const issuedConsultations = useRef(new Set<string>());
  const [messages, setMessages] = useState<ConsultationMessage[]>([]);
  const [consultationId, setConsultationId] = useState<string | null>(null);
  const [sessionExpired, setSessionExpired] = useState(false);
  const [questionError, setQuestionError] = useState("");
  const [loading, setLoading] = useState<"profile" | "question" | null>(null);
  const [error, setError] = useState("");
  const profileKey = birth ? JSON.stringify([birth, asOf]) : "no-profile";
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try { window.localStorage.setItem("jyotai-theme", theme); } catch { /* Storage may be unavailable. */ }
  }, [theme]);
  useEffect(() => { writeShowProvisional(showProvisional); }, [showProvisional]);
  useEffect(() => { writeLanguage(language); document.documentElement.lang = language; }, [language]);
  // Declared after the two preference effects so it runs after them in the same commit:
  // the defaults they write back after a deletion are removed again.
  useEffect(() => { if (deletions > 0) clearLocalData(); }, [deletions]);
  useEffect(() => { if (!aboutView) return; const target = ABOUT_SECTIONS.has(window.location.hash) ? document.getElementById(window.location.hash.slice(1)) : null; if (target) window.requestAnimationFrame(() => target.scrollIntoView?.()); else document.getElementById("top")?.scrollIntoView?.(); }, [aboutView]);
  useEffect(() => { if (workspaceTab === "Dasha" && window.location.hash === "#dasha") window.requestAnimationFrame(() => document.getElementById("dasha")?.scrollIntoView?.()); }, [workspaceTab]);
  useEffect(() => { const syncView = () => { const hash = window.location.hash; setConsultationView(hash === "#ask-jyotishai"); setMatchView(hash === MATCH_HASH); setAboutView((was) => { const about = isAboutHash(hash); if (was && !about && hash.length > 1) window.requestAnimationFrame(() => document.getElementById(hash.slice(1))?.scrollIntoView?.()); return about; }); }; window.addEventListener("hashchange", syncView); return () => window.removeEventListener("hashchange", syncView); }, []);
  // NEXT-CHILDREN-01 (open item 21): on phones the nav scrolls sideways; keep the active item in view.
  useEffect(() => { const active = document.querySelector<HTMLElement>(".sidebar-nav [aria-current=page]"); const nav = active?.closest<HTMLElement>(".sidebar-nav"); if (!active || !nav || nav.scrollWidth <= nav.clientWidth) return; const box = nav.getBoundingClientRect(); const rect = active.getBoundingClientRect(); if (rect.left >= box.left && rect.right <= box.right) return; nav.scrollLeft += rect.left - box.left - (box.width - rect.width) / 2; }, [consultationView, matchView, context]);
  // NEXT-V183: a new chart opens at its results. The form above it is gone by then, and left alone
  // the browser stayed near the page's end.
  const [creations, setCreations] = useState(0);
  useEffect(() => { if (!creations) return; document.getElementById("dashboard")?.scrollIntoView?.({ block: "start", behavior: "instant" }); document.getElementById("profile-heading")?.focus({ preventScroll: true }); }, [creations]);
  async function createProfile(input: BirthInput, instant: string) { const generation = ++consultationGeneration.current; setLoading("profile"); setError(""); setQuestionError(""); setAnalysis(null); setMessages([]); setConsultationId(null); setSessionExpired(false); setWorkspaceTab("Overview"); setConsultationView(false); try { const next = await api.context(input, instant); if (generation === consultationGeneration.current) { setContext(next); setBirth(input); setAsOf(instant); setCreations((count) => count + 1); } } catch (reason) { if (generation === consultationGeneration.current) setError(message(reason)); } finally { if (generation === consultationGeneration.current) setLoading(null); } }
  async function analyze(question: string, displayQuestion = question, reference?: { reference_turn_id: string; claim_ids: string[] }): Promise<boolean> { if (!birth || !asOf || sessionExpired) return false; const generation = consultationGeneration.current; setLoading("question"); setError(""); setQuestionError(""); try { const response = await api.consultation({ birth_input: birth, as_of: asOf, question, ...(showDrafts ? { include_provisional: true } : {}), ...(consultationId ? { consultation_id: consultationId } : {}), ...reference }); if (generation !== consultationGeneration.current) { forgetOrphan(response.state.consultation_id); return false; } issuedConsultations.current.add(response.state.consultation_id); setConsultationId(response.state.consultation_id); setMessages((current) => [...current, { question: displayQuestion, response }]); if (response.analysis) { setAnalysis(response.analysis); setContext(response.analysis.context); } return true; } catch (reason) { if (generation === consultationGeneration.current) { setQuestionError(message(reason)); if (reason instanceof ApiError && reason.status === 409 && reason.message.includes("Start a new consultation")) setSessionExpired(true); } return false; } finally { if (generation === consultationGeneration.current) setLoading(null); } }
  // A consultation that answered after the page moved on (new profile, new consultation or
  // "Delete my data") is deleted on the server at once; nothing will follow it up.
  function forgetOrphan(id: string) { api.forgetConsultations([id]).catch(() => undefined); }
  function agree() { writeConsent(); setConsented(true); }
  async function deleteMyData(): Promise<DeleteOutcome> {
    consultationGeneration.current += 1;
    const ids = [...issuedConsultations.current];
    issuedConsultations.current.clear();
    clearAstroViews();
    setContext(null); setBirth(null); setAsOf(""); setAnalysis(null); setMessages([]); setConsultationId(null); setSessionExpired(false); setQuestionError(""); setError(""); setLoading(null); setWorkspaceTab("Overview"); setConsultationView(false); setMatchView(false); setShowProvisional(false); setPreviewActive(false); setTheme("light"); setLanguage("en"); setConsented(false); setDeletions((count) => count + 1);
    clearLocalData();
    if (!ids.length) return "deleted";
    try { await api.forgetConsultations(ids); return "deleted"; }
    catch { return "local-only"; }
  }
  function newConsultation() { consultationGeneration.current += 1; setMessages([]); setConsultationId(null); setAnalysis(null); setQuestionError(""); setSessionExpired(false); }
  const profileName = context?.birth_input.display_name?.trim() || t("Your profile");
  const showMatch = matchView && Boolean(context) && !aboutView;
  const page: PageName = aboutView ? "About" : showMatch ? "Match two charts" : consultationView && context ? "Consultation" : context ? "Your chart" : "Welcome";
  // NEXT-V181: the tab's title starts with the app's name on every page.
  useEffect(() => { document.title = `AstroAtul · ${t(page === "Welcome" ? "Free Vedic birth chart" : page)}`; }, [page, language]);
  return <main className="preview-app integrated-app" data-preview-theme={theme} data-consultation-view={consultationView && Boolean(context) && !aboutView && !showMatch} data-about-view={aboutView} data-match-view={showMatch}>
    <a className="preview-skip" href="#birth-profile">{t("Skip to birth details")}</a>
    <aside className="preview-sidebar" aria-label={t("Main navigation")}>
      <a className="preview-brand" href="#top" aria-label={t("AstroAtul home")}><Wordmark className="brand-wordmark" decorative /></a>
      <div className="sidebar-caption">{t("YOUR SPACE")}</div>
      <nav className="sidebar-nav" aria-label={t("Dashboard sections")}>
        <a href="#top" onClick={() => { setConsultationView(false); setAboutView(false); setMatchView(false); }}><span aria-hidden="true">◈</span> {t("Overview")}</a>
        <a href={context ? "#profile-heading" : "#birth-profile"} onClick={() => { setConsultationView(false); setAboutView(false); setMatchView(false); }}><span aria-hidden="true">✧</span> {t("Birth details")}</a>
        {context && <><a href="#workspace-heading" onClick={() => { setConsultationView(false); setWorkspaceTab("Overview"); }}><span aria-hidden="true">◇</span> {t("Kundli")}</a><a href="#dasha" onClick={() => { setConsultationView(false); setWorkspaceTab("Dasha"); }}><span aria-hidden="true">◷</span> {t("Dasha")}</a><a href="#ask-jyotishai" className={consultationView && !showMatch ? "nav-selected" : undefined} aria-current={consultationView && !showMatch ? "page" : undefined} onClick={() => { setConsultationView(true); setMatchView(false); }}><span aria-hidden="true">✦</span> {t("Consultation")}</a><a href={MATCH_HASH} className={showMatch ? "nav-selected" : undefined} aria-current={showMatch ? "page" : undefined} onClick={() => { setMatchView(true); setConsultationView(false); setAboutView(false); }}><span aria-hidden="true">⚭</span> {t("Match two charts")}</a><a href="#insights-heading" onClick={() => { setConsultationView(false); setMatchView(false); }}><span aria-hidden="true">✶</span> {t("Evidence")}</a></>}
        <a href="#about" className={aboutView ? "nav-selected" : undefined} aria-current={aboutView ? "page" : undefined} onClick={() => { setConsultationView(false); setAboutView(true); }}><span aria-hidden="true">ⓘ</span> {t("About")}</a>
      </nav>
      <div className="sidebar-divider" />
      <p className="sidebar-note">{t(HOW_IT_IS_MADE)}</p>
      {context && <div className="sidebar-bottom"><div className="sidebar-avatar">{profileName.charAt(0).toUpperCase()}</div><div><strong>{profileName}</strong><span>{t("Private birth profile")}</span></div></div>}
    </aside>
    <div className="preview-main" id="top">
      <header className="preview-topbar"><div className="topbar-trail">{page !== "Welcome" && t(page)}</div><div className="topbar-actions"><div className="language-switch" role="group" aria-label="Language / भाषा"><button type="button" lang="en" aria-pressed={language === "en"} onClick={() => setLanguage("en")}>English</button><button type="button" lang="hi" aria-pressed={language === "hi"} onClick={() => setLanguage("hi")}>हिंदी</button></div><span className="demo-pill"><span /> {t(context ? "CALCULATED CHART" : "CREATE YOUR CHART")}</span><button type="button" className="theme-button" aria-label={t(theme === "light" ? "Switch to dark theme" : "Switch to light theme")} aria-pressed={theme === "dark"} onClick={() => setTheme(theme === "light" ? "dark" : "light")}><span aria-hidden="true">{theme === "light" ? "☾" : "☀"}</span><span>{t(theme === "light" ? "Dark" : "Light")}</span></button></div></header>
      <div className="preview-content">
        {aboutView && <About onDelete={deleteMyData} />}
        {showMatch && birth && <MatchCharts key={`match:${profileKey}:${deletions}:${language}`} birth={birth} profileName={profileName} />}
        <div className="app-views" hidden={aboutView || showMatch}>
        <section className="preview-hero brand-hero" aria-labelledby="hero-heading"><div className="hero-copy"><div className="hero-kicker">{t("Evidence-based horoscope calculations")}</div><p className="hero-name">{t("AstroAtul")}</p><h1 id="hero-heading">{t(TAGLINE)}</h1><p>{t(WHAT_IT_OFFERS)}</p><div className="hero-cta"><a className="gold-button" href={context ? "#workspace-heading" : "#birth-profile"}>{t(context ? "Explore your chart" : "Create your birth chart")} <span aria-hidden="true">↗</span></a><span>{t("Vedic astrology · clear by design")}</span></div></div><div className="hero-art"><OrbitArtwork/></div></section>
        {error && !questionError && <div className="notice error" role="alert"><strong>{t("We couldn’t create your chart.")}</strong><span>{error}</span></div>}
        {!context && <div className="start-panel">
          <WhatYouGet />
          {!consented && <ConsentNotice onAgree={agree} />}
          {consented && <BirthProfile key={`profile:${deletions}`} onSubmit={createProfile} loading={loading === "profile"} />}
        </div>}
        {context && birth && <div id="dashboard"><ProfileStrip context={context} /><details className="profile-editor" key={`details:${profileKey}`}><summary>{t("Edit birth details")}</summary><BirthProfile key={`editor:${profileKey}`} initialBirth={birth} initialAsOf={asOf} onSubmit={createProfile} loading={loading === "profile"} /></details><Workspace key={`workspace:${profileKey}:${language}`} context={context} asOf={asOf} active={workspaceTab} onActiveChange={setWorkspaceTab} /><HoroscopeDownload key={`download:${profileKey}:${language}`} birth={birth} asOf={asOf} /><HouseLordsSection key={`house-lords:${profileKey}:${deletions}:${language}`} birth={birth} /><YogasSection key={`yogas:${profileKey}:${deletions}:${language}`} birth={birth} /><TransitsSection key={`transits:${profileKey}:${deletions}:${language}`} birth={birth} /><GovernedInsights key={`insights:${profileKey}:${language}`} birth={birth} asOf={asOf} /><QuestionAnalysis key={`consultation:${profileKey}`} result={analysis} messages={messages} onNewConsultation={newConsultation} onAnalyze={analyze} loading={loading !== null} error={questionError} sessionExpired={sessionExpired} showProvisional={showDrafts} onShowProvisionalChange={setShowProvisional} horoscope={{ birth, asOf }} /></div>}
          {!(consultationView && context) && <Consultation id="personal-consultation" />}
        </div>
        {previewActive && <PreviewBadge />}
        <footer className="preview-footer"><span>✦ {t("AstroAtul")} <small className="app-version">{APP_VERSION}</small></span><div className="footer-notes"><p className="footer-disclaimer">{t(FREE_SERVICE)}</p><ConsultationNote className="footer-disclaimer" /><p className="footer-disclaimer">{t(DISCLAIMER_SHORT)}</p></div><nav className="footer-links" aria-label={t("About and privacy")}><a href="#about" onClick={() => setAboutView(true)}>{t("About, privacy and disclaimer")}</a><a href="#about-your-data" onClick={() => setAboutView(true)}>{t(DELETE_LABEL)}</a><SiteLinks page={page} /></nav><VisitCount /></footer>
      </div>
    </div>
  </main>;
}

function ProfileStrip({ context }: { context: Context }) {
  const moon = context.d1.planets.find((planet) => planet.body === "moon");
  const name = context.birth_input.display_name?.trim();
  return <section className="profile-strip" aria-labelledby="profile-heading"><div className="profile-identity"><div className="profile-monogram">{name?.charAt(0).toUpperCase() || "✦"}<span>✦</span></div><div><span className="section-kicker">{t("THE BIRTH PROFILE")}</span><h2 id="profile-heading" tabIndex={-1}>{name ? tf("{name}’s Vedic profile", { name }) : t("Your Vedic profile")}</h2><details className="profile-private"><summary>{t("View birth details")}</summary><p>{context.birth_input.birth_date} · {context.birth_input.birth_time.slice(0, 5)} · {context.birth_input.place_name || t("Birthplace selected")}</p></details><div className="profile-assurances"><span>{t("Approved reading")}</span><span>{t("Deterministic chart calculation")}</span></div></div></div><div className="profile-stat"><span>{t("ASCENDANT")} <i>✦</i></span><strong><GlyphTile as="b" kind="sign" name={context.d1.ascendant?.sign} tileClass="sign-tile" hue="ascendant" /> {context.d1.ascendant?.sign ? signName(context.d1.ascendant.sign) : t("Unavailable")}</strong><small>{t("Calculated D1 placement")}</small></div><div className="profile-stat"><span>{t("MOON SIGN")} <i>✦</i></span><strong><GlyphTile as="b" kind="sign" name={moon?.sign} tileClass="sign-tile" hue="moon" /> {moon?.sign ? signName(moon.sign) : t("Unavailable")}</strong><small>{t("Calculated D1 placement")}</small></div><div className="profile-stat"><span>{t("CHART METHOD")}</span><strong>{t("Sidereal · D1")}</strong><small>{t("Lahiri · North Indian")}</small></div></section>;
}

const MATCH_HASH = "#match-charts";

function isAboutHash(hash: string) { return hash === "#about" || ABOUT_SECTIONS.has(hash); }

function message(reason: unknown) { return reason instanceof Error ? t(reason.message) : t("The deterministic service is temporarily unavailable."); }
