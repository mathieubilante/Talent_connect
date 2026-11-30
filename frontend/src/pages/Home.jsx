import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { t } from "../i18n.js";
import api, { getRole } from "../api";
import CompanyLogo from "../components/CompanyLogo.jsx";
import { BellArt, ChatArt, CvArt, HeroArt, LockArt, MatchArt } from "../components/Illustrations.jsx";
import SearchBar from "../components/SearchBar.jsx";
import { timeAgo } from "../utils";
import { sectorLabel } from "../sectors.js";

const FALLBACK_SECTORS = ["Technologie", "Finance", "Agriculture", "Marketing", "Santé", "Éducation"];
const showcase = () => [
  { Art: MatchArt, title: t("sc1_t"),
    points: [t("sc1_1"), t("sc1_2"),
             t("sc1_3"), t("sc1_4")] },
  { Art: CvArt, title: t("sc2_t"),
    points: [t("sc2_1"), t("sc2_2"),
             t("sc2_3")] },
  { Art: ChatArt, title: t("sc3_t"),
    points: [t("sc3_1"), t("sc3_2"),
             t("sc3_3"), t("sc3_4")] },
  { Art: BellArt, title: t("sc4_t"),
    points: [t("sc4_1"), t("sc4_2"),
             t("sc4_3")] },
  { Art: LockArt, title: t("sc5_t"),
    points: [t("sc5_1"), t("sc5_2"),
             t("sc5_3")] },
];


export default function Home() {
  const role = getRole();
  const navigate = useNavigate();
  const [stats, setStats] = useState(null);
  const [meta, setMeta] = useState(null);
  const [latest, setLatest] = useState([]);
  const [companies, setCompanies] = useState([]);

  useEffect(() => {
    api.get("/public/stats").then((r) => setStats(r.data)).catch(() => {});
    api.get("/public/meta").then((r) => setMeta(r.data)).catch(() => {});
    api.get("/public/offers", { params: { page_size: 6 } }).then((r) => setLatest(r.data.items)).catch(() => {});
    api.get("/public/companies").then((r) => setCompanies(r.data.slice(0, 6))).catch(() => {});
  }, []);

  const search = (f) => {
    const p = new URLSearchParams(Object.entries(f).filter(([, v]) => v));
    navigate(`/offers?${p.toString()}`);
  };
  const sectors = meta && meta.sectors.length ? meta.sectors : FALLBACK_SECTORS.map((name) => ({ name, count: null }));

  return (
    <>
      <section className="hero2">
        <img className="hero-bg" src="/images/hero.jpg" alt="" onError={(e) => { e.currentTarget.style.display = "none"; }} />
        <HeroArt />
        <h1>{t("hero_title")}</h1>
        <p>{t("hero_sub")}</p>
        <SearchBar big onSearch={search} />
        {meta && meta.skills.length > 0 && (
          <div className="popular">
            <span>{t("popular")}</span>
            {meta.skills.slice(0, 6).map((s) => <Link key={s.name} to={`/offers?q=${encodeURIComponent(s.name)}`}>{s.name}</Link>)}
          </div>
        )}
        {stats && stats.offers > 0 && (
          <div className="stats-row">
            <div><b>{stats.offers}</b><span>{t("stat_offers")}</span></div>
            <div><b>{stats.companies}</b><span>{t("stat_companies")}</span></div>
            <div><b>{stats.candidates}</b><span>{t("stat_candidates")}</span></div>
          </div>
        )}
      </section>

      <h2 className="section-title">{t("sectors_title")}</h2>
      <div className="categories">
        {sectors.map((s) => (
          <Link key={s.name} to={`/offers?sector=${encodeURIComponent(s.name)}`} className="category">
            <b>{sectorLabel(s.name)}</b>{s.count !== null && <span>{s.count} {s.count > 1 ? t("sec_offers") : t("sec_offer")}</span>}
          </Link>
        ))}
      </div>

      <div className="row section-head">
        <h2>{t("recent_title")}</h2>
        <Link to="/offers" className="link">{t("see_all_offers")}</Link>
      </div>
      {latest.length === 0 && <p className="muted">{t("no_offer")}</p>}
      <div className="mini-grid">
        {latest.map((o) => (
          <Link key={o.id} to={`/offers/${o.id}`} className="card mini-offer">
            <CompanyLogo name={o.company_name} size={44} />
            <div>
              <h3>{o.title}</h3>
              <p className="muted small">{o.company_name} · 📍 {o.location || "—"}</p>
              <p className="small"><span className={`tag ${o.offer_type}`}>{o.offer_type}</span> <span className="muted">{timeAgo(o.created_at)}</span></p>
            </div>
          </Link>
        ))}
      </div>

      {companies.length > 0 && (
        <>
          <div className="row section-head">
            <h2>{t("companies_hiring")}</h2>
            <Link to="/companies" className="link">{t("all_companies")}</Link>
          </div>
          <div className="mini-grid">
            {companies.map((c) => (
              <Link key={c.id} to={`/companies/${c.id}`} className="card mini-offer">
                <CompanyLogo name={c.name} size={44} />
                <div>
                  <h3>{c.name}</h3>
                  <p className="muted small">{c.sector || "—"}{c.city ? ` · ${c.city}` : ""}</p>
                  <p className="small"><b>{c.active_offers}</b> offre{c.active_offers > 1 ? "s" : ""} active{c.active_offers > 1 ? "s" : ""}</p>
                </div>
              </Link>
            ))}
          </div>
        </>
      )}

      <h2 className="section-title">{t("features_title")}</h2>
      {showcase().slice(0, 3).map(({ Art, title, points }, i) => (
        <section key={title} className={`showcase ${i % 2 ? "reverse" : ""}`}>
          <div className="showcase-text">
            <h3>{title}</h3>
            <ul>{points.map((p) => <li key={p}>{p}</li>)}</ul>
          </div>
          <div className="showcase-art"><Art /></div>
        </section>
      ))}

      <h2 className="section-title">{t("how_title")}</h2>
      <div className="steps">
        <div className="card"><span className="num">1</span><h3>{t("step1_t")}</h3><p className="muted">{t("step1_p")}</p></div>
        <div className="card"><span className="num">2</span><h3>{t("step2_t")}</h3><p className="muted">{t("step2_p")}</p></div>
        <div className="card"><span className="num">3</span><h3>{t("step3_t")}</h3><p className="muted">{t("step3_p")}</p></div>
      </div>

      {role !== "company" && (
        <section className="cta-band">
          <div><h2>{t("recruit_q")}</h2><p>{t("recruit_p")}</p></div>
          <Link to="/login?mode=register&role=company" className="btn big">{t("publish_btn")}</Link>
        </section>
      )}
    </>
  );
}
