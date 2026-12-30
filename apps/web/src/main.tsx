import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
import { countVisit } from "./lib/visits";
import "./theme/tokens.css";
import "./styles.css";
import "./premium.css";
import "./celestial-ui.css";
import "./recovery.css";
import "./preview/preview.css";
import "./integration.css";
import "./privacy.css";
import "./theme/accent-geometry.css";
import "./theme/components.css";
import "./brand.css";

// NEXT-TAP: Safari on iPhones shows :active only on a page that listens for touches.
document.addEventListener("touchstart", () => undefined, { passive: true });

countVisit();

createRoot(document.getElementById("root")!).render(<StrictMode><App /></StrictMode>);
