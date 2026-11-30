import { useNavigate } from "react-router-dom";
import PersonalInfoForm from "../components/PersonalInfoForm.jsx";
import Seo from "../components/Seo.jsx";
import { t } from "../i18n.js";

/* Premier passage après l'inscription (e-mail ou Google). Les mêmes champs se modifient ensuite dans Mon compte. */
export default function CompleteProfile() {
  const navigate = useNavigate();
  return (
    <div className="card" style={{ maxWidth: 640, margin: "20px auto" }}>
      <Seo title={t("seo_profile_t")} description={t("seo_profile_d")} />
      <h2>{t("cp_title")}</h2>
      <p className="muted">{t("cp_help")}</p>
      <PersonalInfoForm onSaved={() => navigate("/candidate")} />
    </div>
  );
}
