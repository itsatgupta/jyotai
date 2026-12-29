import { useId, useRef, useState } from "react";
import "./HoroscopeDownload.css";
import { ApiError, api } from "../lib/api";
import type { BirthInput } from "../lib/contracts";
import { currentLanguage, t, textLanguage, type Language } from "../lib/i18n";

// NEXT-V150: "Download my horoscope (PDF)". The PDF is made by the API when the button is pressed,
// in the answer's language (NEXT-V192; the page's, where there is no answer), and handed to this browser as a file; no copy is kept anywhere, and the
// object URL that carries it to the download is released at once.
export const DOWNLOAD_LABEL = "Download my horoscope (PDF)";
export const DOWNLOAD_NOTE = "Made when you press the button and sent only to your browser; AstroAtul keeps no copy.";

function save(file: Blob, name: string) {
  const url = URL.createObjectURL(file);
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  document.body.append(link);
  link.click();
  link.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function HoroscopeDownload({ birth, asOf, language = currentLanguage() }: { birth: BirthInput; asOf: string; language?: Language }) {
  const [state, setState] = useState<"idle" | "busy" | "done" | "error">("idle");
  const [error, setError] = useState("");
  const busy = useRef(false);
  const noteId = useId();
  async function download() {
    if (busy.current) return;
    busy.current = true;
    setState("busy");
    try {
      save(await api.horoscopePdf(birth, asOf, language), language === "hi" ? "astroatul-horoscope-hindi.pdf" : "astroatul-horoscope.pdf");
      setState("done");
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : t("The service is temporarily unavailable. Please try again.", language));
      setState("error");
    } finally { busy.current = false; }
  }
  return <div className="horoscope-download" lang={textLanguage(t(DOWNLOAD_LABEL, language))}>
    <button type="button" onClick={() => void download()} aria-disabled={state === "busy"} aria-describedby={noteId}><span aria-hidden="true">⤓</span> {t(DOWNLOAD_LABEL, language)}</button>
    <p id={noteId}>{t(DOWNLOAD_NOTE, language)}</p>
    <p role="status" className="horoscope-download-status">{state === "busy" ? t("Preparing your PDF… This can take up to half a minute.", language) : state === "done" ? t("Your PDF is ready: look in your downloads.", language) : state === "error" ? error : ""}</p>
  </div>;
}
