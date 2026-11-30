import { Link } from "react-router-dom";
import { t } from "../i18n.js";
import ThemeToggle from "./ThemeSwitcher.jsx";
import LangSwitch from "./LangSwitch.jsx";

/* Menu plein écran sur téléphone : les fonctions regroupées par catégories, en grandes cases. */
const ICON = { "/offers": "🔎", "/companies": "🏢", "/candidate": "👤", "/billing": "💳", "/kyc": "🪪", "/security": "🛡️",
  "/account": "⚙️", "/notifications": "🔔", "/company": "🏢", "/import": "📥", "/admin": "🛠️", "/login": "🔑", "/parametres": "⚙️" };
// Icônes des adresses avec paramètres (emplois, stages, inscription recruteur, inscription)
const ICON_FULL = {
  "/offers?offer_type=emploi": "💼",
  "/offers?offer_type=stage": "🎓",
  "/login?mode=register&role=company": "📢",
  "/login?mode=register": "✨",
};
const iconFor = (to) => ICON_FULL[to] || ICON[to.split("?")[0]] || "•";

const MENU = {
  candidate: [["/candidate", "menu_space"], ["/billing", "menu_subscription"], ["/kyc", "menu_documents"], ["/security", "menu_security"], ["/account", "menu_account"], ["/notifications", "menu_notifications"]],
  company: [["/company", "menu_company_space"], ["/import", "menu_import"], ["/billing", "menu_subscription"], ["/kyc", "menu_documents"], ["/security", "menu_security"], ["/account", "menu_account"], ["/notifications", "menu_notifications"]],
  admin: [["/admin", "menu_admin"], ["/notifications", "menu_notifications"]],
};

function Tiles({ items, onPick }) {
  return (
    <div className="mm-grid">
      {items.map(([to, label]) => (
        <Link key={to + label} to={to} className="mm-tile" onClick={onPick}>
          <span className="mm-ico">{iconFor(to)}</span>
          <span>{label}</span>
        </Link>
      ))}
    </div>
  );
}

export default function MobileMenu({ role, onClose, onLogout }) {
  const explore = [["/offers?offer_type=emploi", "nav_jobs"], ["/offers?offer_type=stage", "nav_internships"],
    ["/companies", "nav_companies"], ["/login?mode=register&role=company", "nav_recruiters"]];
  const mySpace = role ? (MENU[role] || []) : [];
  return (
    <div className="mm-overlay" role="dialog" aria-modal="true" aria-label={t("mm_title")}>
      <div className="mm-head">
        <strong>{t("mm_title")}</strong>
        <button type="button" className="mm-close" onClick={onClose} aria-label={t("mm_close")}>✕</button>
      </div>
      <section className="mm-section">
        <h4>{t("mm_explore")}</h4>
        <Tiles items={explore.map(([to, k]) => [to, t(k)])} onPick={onClose} />
      </section>
      {role && (
        <section className="mm-section">
          <h4>{t("mm_my_space")}</h4>
          <Tiles items={mySpace.map(([to, k]) => [to, t(k)])} onPick={onClose} />
        </section>
      )}
      <section className="mm-section">
        <h4>{t("mm_account")}</h4>
        {role ? (
          <button type="button" className="btn-outline full" onClick={onLogout}>{t("menu_logout")}</button>
        ) : (
          <Tiles items={[["/login", t("nav_login")], ["/login?mode=register", t("nav_signup")]]} onPick={onClose} />
        )}
      </section>
      <section className="mm-section">
        <Tiles items={[["/parametres", t("st_title")]]} onPick={onClose} />
      </section>
    </div>
  );
}
