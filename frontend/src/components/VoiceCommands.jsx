import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { getLang, t } from "../i18n.js";

/* Commandes vocales de navigation. Le micro ne s'active que sur clic, jamais en permanence.
   Disponible seulement si le navigateur sait reconnaître la parole. */
const SpeechRecognitionAPI = typeof window !== "undefined" ? (window.SpeechRecognition || window.webkitSpeechRecognition) : null;

const COMMANDS = [
  { to: "/offers?offer_type=stage", words: ["stage", "stages", "internship", "internships", "تدريب", "تربص"] },
  { to: "/offers", words: ["offre", "offres", "emploi", "emplois", "job", "jobs", "offer", "offers", "وظيفة", "وظائف", "عروض"] },
  { to: "/companies", words: ["entreprise", "entreprises", "company", "companies", "شركة", "شركات"] },
  { to: "/billing", words: ["abonnement", "abonnements", "subscription", "subscribe", "اشتراك", "اشتراكات"] },
  { to: "/notifications", words: ["notification", "notifications", "إشعار", "إشعارات"] },
  { to: "/account", words: ["compte", "account", "حساب"] },
  { to: "/parametres", words: ["paramètres", "parametres", "réglages", "settings", "الإعدادات"] },
  { to: "/", words: ["accueil", "home", "الرئيسية"] },
];

const LANG_CODE = { fr: "fr-FR", en: "en-US", ar: "ar-SA" };

function findRoute(transcript) {
  const text = transcript.toLowerCase();
  for (const c of COMMANDS) {
    if (c.words.some((w) => text.includes(w.toLowerCase()))) return c.to;
  }
  return null;
}

export default function VoiceCommands() {
  const navigate = useNavigate();
  const [listening, setListening] = useState(false);
  const [message, setMessage] = useState("");
  if (!SpeechRecognitionAPI) return null;

  const listen = () => {
    setMessage("");
    const rec = new SpeechRecognitionAPI();
    rec.lang = LANG_CODE[getLang()] || "fr-FR";
    rec.interimResults = false;
    rec.maxAlternatives = 1;
    rec.onstart = () => setListening(true);
    rec.onend = () => setListening(false);
    rec.onerror = () => setMessage(t("vc_error"));
    rec.onresult = (event) => {
      const transcript = event.results[0][0].transcript;
      const to = findRoute(transcript);
      if (to === null) {
        setMessage(`${t("vc_unknown")} « ${transcript} »`);
      } else {
        setMessage(`${t("vc_going")} ${transcript}`);
        navigate(to);
      }
    };
    rec.start();
  };

  return (
    <div className="voice-wrap">
      <button type="button" className={`voice-btn ${listening ? "on" : ""}`} onClick={listen}
              aria-label={t("vc_button")} title={t("vc_button")}>🎙️</button>
      {(listening || message) && (
        <div role="status" aria-live="polite" className="voice-msg">{listening ? t("vc_listening") : message}</div>
      )}
    </div>
  );
}
