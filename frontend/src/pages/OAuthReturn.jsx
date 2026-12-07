import { useEffect, useState } from "react";
import { saveSession } from "../api";
import { t } from "../i18n.js";

/* Retour de GitHub ou LinkedIn : on lit la session (dans le fragment de l'adresse, jamais envoyé au serveur),
   on l'enregistre comme pour une connexion classique, puis on ouvre l'espace concerné. */
export default function OAuthReturn() {
  const [error, setError] = useState("");
  useEffect(() => {
    const params = new URLSearchParams(window.location.hash.replace(/^#/, ""));
    if (params.get("erreur")) {
      setError(params.get("erreur"));
      return;
    }
    try {
      const b64 = (params.get("r") || "").replace(/-/g, "+").replace(/_/g, "/");
      const bytes = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
      const data = JSON.parse(new TextDecoder().decode(bytes));
      saveSession(data);
      window.history.replaceState(null, "", "/oauth-retour");
      const target = data.role === "admin" ? "/admin" : data.role === "company" ? "/company" : "/candidate";
      window.location.replace(target);
    } catch {
      setError(t("oa_failed"));
    }
  }, []);
  return (
    <div className="card" style={{ maxWidth: 480, margin: "40px auto", textAlign: "center" }}>
      {error ? (
        <>
          <p className="error">{error}</p>
          <a className="btn" href="/login">{t("oa_back")}</a>
        </>
      ) : (
        <p className="muted">{t("oa_busy")}</p>
      )}
    </div>
  );
}
