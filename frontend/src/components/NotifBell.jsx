import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import api from "../api";
import { getLang, t } from "../i18n.js";

/* Cloche avec liste déroulante : 5 dernières notifications, non lues en évidence. */
const ICON = (m = "") => {
  const s = m.toLowerCase();
  if (/message/.test(s)) return "💬";
  if (/candidature|offre|présélection|entretien|décision/.test(s)) return "📝";
  if (/paiement|abonnement|reçu/.test(s)) return "💳";
  if (/sécurité|connexion|session|alerte/.test(s)) return "🔒";
  return "🔔";
};

function ago(iso) {
  if (!iso) return "";
  const diff = (new Date(iso).getTime() - Date.now()) / 1000;
  const rtf = new Intl.RelativeTimeFormat(getLang(), { numeric: "auto" });
  const units = [["day", 86400], ["hour", 3600], ["minute", 60]];
  for (const [unit, sec] of units) {
    if (Math.abs(diff) >= sec) return rtf.format(Math.round(diff / sec), unit);
  }
  return rtf.format(0, "minute");
}

export default function NotifBell() {
  const [open, setOpen] = useState(false);
  const [items, setItems] = useState([]);
  const [unread, setUnread] = useState(0);
  const boxRef = useRef(null);

  const load = () => api.get("/notifications")
    .then((r) => { setItems(r.data.items.slice(0, 5)); setUnread(r.data.unread); })
    .catch(() => {});

  useEffect(() => {
    load();
    const timer = setInterval(load, 60000);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    const close = (e) => { if (boxRef.current && !boxRef.current.contains(e.target)) setOpen(false); };
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, []);

  const readAll = async () => {
    await api.post("/notifications/read-all").catch(() => {});
    load();
  };

  return (
    <div className="notif-wrap" ref={boxRef}>
      <button type="button" className="bell" aria-label={t("nb_title")} title={t("nb_title")}
              onClick={() => { setOpen(!open); if (!open) load(); }}>
        🔔{unread > 0 && <b>{unread}</b>}
      </button>
      {open && (
        <div className="notif-panel" role="dialog" aria-label={t("nb_title")}>
          <div className="notif-head">
            <strong>{t("nb_title")}</strong>
            {unread > 0 && <button type="button" className="link small-link" onClick={readAll}>{t("nb_read_all")}</button>}
          </div>
          {items.length === 0 && <p className="muted small">{t("nt_empty")}</p>}
          {items.map((n) => (
            <div key={n.id} className={`notif-item ${n.is_read ? "" : "unread"}`}>
              <span className="notif-ico">{ICON(n.message)}</span>
              <div>
                <p>{n.message}</p>
                <small className="muted">{ago(n.created_at)}</small>
              </div>
            </div>
          ))}
          <Link to="/notifications" className="notif-all" onClick={() => setOpen(false)}>{t("nb_see_all")}</Link>
        </div>
      )}
    </div>
  );
}
