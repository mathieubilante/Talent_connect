import { useEffect, useState } from "react";
import api, { errorMessage } from "../api";
import Avatar from "./Avatar.jsx";
import { schoolsList, activitiesList } from "./suggestions.js";
import { t } from "../i18n.js";

/* Informations personnelles du candidat : UN seul formulaire, utilisé à l'inscription (complétion)
   et dans Mon compte (modification). Téléphone retiré de la plateforme. */
const ageOf = (iso) => {
  if (!iso) return null;
  const b = new Date(iso), n = new Date();
  let a = n.getFullYear() - b.getFullYear();
  if (n.getMonth() < b.getMonth() || (n.getMonth() === b.getMonth() && n.getDate() < b.getDate())) a--;
  return a;
};

export default function PersonalInfoForm({ onSaved }) {
  const [form, setForm] = useState({ first_name: "", last_name: "", birth_date: "", school: "", occupation: "" });
  const [hasPhoto, setHasPhoto] = useState(false);
  const [photoVersion, setPhotoVersion] = useState(0);
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));
  const age = ageOf(form.birth_date);
  const today = new Date().toISOString().slice(0, 10);

  useEffect(() => {
    api.get("/profile/candidate").then((r) => {
      const c = r.data;
      setForm({ first_name: c.first_name || "", last_name: c.last_name || "", birth_date: c.birth_date || "",
                school: c.school || "", occupation: c.occupation || "" });
      setHasPhoto(c.has_avatar);
    }).catch((e) => setError(errorMessage(e)));
  }, []);

  const save = async (e) => {
    e.preventDefault();
    setError(""); setInfo(""); setBusy(true);
    try {
      await api.put("/profile/candidate", { ...form, birth_date: form.birth_date || null });
      setInfo(t("pi_saved") + " ✓");
      if (onSaved) onSaved();
    } catch (err) { setError(errorMessage(err)); }
    setBusy(false);
  };

  const uploadPhoto = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    setError("");
    const data = new FormData();
    data.append("file", file);
    try {
      await api.post("/profile/avatar", data);
      setHasPhoto(true);
      setPhotoVersion((v) => v + 1);
    } catch (err) { setError(errorMessage(err)); }
    e.target.value = "";
  };

  return (
    <div>
      <div className="row gap" style={{ justifyContent: "flex-start", marginBottom: 14 }}>
        <Avatar hasPhoto={hasPhoto} initials={(form.first_name[0] || "?").toUpperCase()} size={84} refreshKey={photoVersion} />
        <label style={{ margin: 0 }}>{t("pi_photo")} (JPG, PNG ou WebP, 2 Mo max)
          <input type="file" accept="image/jpeg,image/png,image/webp" onChange={uploadPhoto} />
        </label>
      </div>
      <form onSubmit={save}>
        <div className="grid">
          <label>Prénom *<input value={form.first_name} onChange={set("first_name")} required /></label>
          <label>Nom *<input value={form.last_name} onChange={set("last_name")} required /></label>
          <label>{t("pi_birth")} *
            <input type="date" max={today} value={form.birth_date} onChange={set("birth_date")} required />
          </label>
          <label>Âge
            <input value={age === null ? "" : `${age} ans`} readOnly style={{ background: "#f4f6f8" }} />
          </label>
        </div>
        <label>{t("pi_school")} *
          <input list="liste-etablissements" value={form.school} onChange={set("school")} placeholder="ex. École Nationale Polytechnique" required />
          <datalist id="liste-etablissements">{schoolsList().map((x) => <option key={x} value={x} />)}</datalist>
        </label>
        <label>{t("pi_occupation")} *
          <input list="liste-activites" value={form.occupation} onChange={set("occupation")} placeholder="ex. Étudiant(e), comptable, développeur…" required />
          <datalist id="liste-activites">{activitiesList().map((x) => <option key={x} value={x} />)}</datalist>
        </label>
        {error && <p className="error">{error}</p>}
        {info && <p className="info">{info}</p>}
        <button className="btn full" type="submit" disabled={busy}>{busy ? "Enregistrement…" : "Enregistrer"}</button>
      </form>
    </div>
  );
}
