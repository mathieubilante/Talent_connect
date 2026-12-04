import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App.jsx";
import ErrorBoundary from "./components/ErrorBoundary.jsx";

// Après une mise en ligne, une ancienne page peut demander un fichier qui n'existe plus : on recharge une seule fois.
window.addEventListener("vite:preloadError", () => {
  if (!sessionStorage.getItem("reloaded-after-deploy")) {
    sessionStorage.setItem("reloaded-after-deploy", "1");
    window.location.reload();
  }
});
import { applyMode, getMode } from "./components/ThemeSwitcher.jsx";
import { applyLang, getLang } from "./i18n.js";
import "./styles.css";

applyMode(getMode());   // clair, sombre ou automatique (téléphone / ordinateur)
applyLang(getLang());   // langue et sens d'écriture (RTL pour l'arabe), avant l'affichage

ReactDOM.createRoot(document.getElementById("root")).render(
  <BrowserRouter>
    <ErrorBoundary><App /></ErrorBoundary>
  </BrowserRouter>
);

// Application installable : le service worker n'est enregistré que sur le site publié (pas en développement)
if ("serviceWorker" in navigator && import.meta.env.PROD) {
  window.addEventListener("load", () => navigator.serviceWorker.register("/sw.js").catch(() => {}));
}
