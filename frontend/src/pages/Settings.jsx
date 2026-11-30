import { Link } from "react-router-dom";
import { t } from "../i18n.js";
import LangSwitch from "../components/LangSwitch.jsx";
import ThemeToggle from "../components/ThemeSwitcher.jsx";
import Seo from "../components/Seo.jsx";

/* Paramètres de l'application : langue et affichage. Accessible à tous, connectés ou non. */
export default function Settings() {
  return (
    <div className="card" style={{ maxWidth: 560, margin: "20px auto" }}>
      <Seo title={t("st_title")} description={t("st_theme_help")} />
      <h2>{t("st_title")}</h2>
      <h3>{t("st_lang")}</h3>
      <LangSwitch />
      <h3 style={{ marginTop: 22 }}>{t("st_theme")}</h3>
      <p className="muted small">{t("st_theme_help")}</p>
      <ThemeToggle />
      <p style={{ marginTop: 22 }}><Link to="/" className="link">← {t("nf_home")}</Link></p>
    </div>
  );
}
