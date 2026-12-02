import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import api from "../api";
import { t } from "../i18n.js";

const reduced = () => typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

/* Chiffre qui grimpe jusqu'à sa valeur quand il devient visible. */
function Counter({ value, label }) {
  const ref = useRef(null);
  const [seen, setSeen] = useState(false);
  const [n, setN] = useState(0);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const io = new IntersectionObserver(([e]) => { if (e.isIntersecting) { setSeen(true); io.disconnect(); } }, { threshold: 0.4 });
    io.observe(el);
    return () => io.disconnect();
  }, []);
  useEffect(() => {
    if (!seen) return;
    if (reduced()) { setN(value); return; }
    let start = null;
    const step = (ts) => {
      if (start === null) start = ts;
      const k = Math.min(1, (ts - start) / 1200);
      setN(Math.round(value * k));
      if (k < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }, [seen, value]);
  return <div className="counter" ref={ref}><b>{n}</b><span>{label}</span></div>;
}

/* Section d'accueil visiteur : chiffres animés et dernières offres défilantes. */
export default function Discover() {
  const [stats, setStats] = useState(null);
  const [offers, setOffers] = useState([]);
  useEffect(() => {
    api.get("/public/stats").then((r) => setStats(r.data)).catch(() => {});
    api.get("/public/offers", { params: { page: 1, page_size: 8 } }).then((r) => setOffers(r.data.items || [])).catch(() => {});
  }, []);
  return (
    <section className="discover">
      <h3 className="discover-title">{t("dc_title")}</h3>
      {stats && (
        <div className="counters">
          <Counter value={stats.offers} label={t("stat_offers")} />
          <Counter value={stats.companies} label={t("stat_companies")} />
          <Counter value={stats.candidates} label={t("stat_candidates")} />
        </div>
      )}
      <h4 className="discover-sub">{t("dc_latest")}</h4>
      {offers.length === 0 && <p className="muted small">{t("dc_empty")}</p>}
      <div className="offer-strip">
        {offers.map((o) => (
          <Link key={o.id} to={`/offers/${o.id}`} className="strip-card">
            <span className="strip-type">{o.offer_type === "stage" ? t("dc_intern") : t("dc_job")}</span>
            <b>{o.title}</b>
            <small>{o.company_name}{o.location ? ` · ${o.location}` : ""}</small>
          </Link>
        ))}
      </div>
      {offers.length > 0 && <Link to="/offers" className="link">{t("dc_see_all")}</Link>}
    </section>
  );
}
