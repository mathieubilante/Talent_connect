import { useEffect, useState } from "react";
import api, { errorMessage } from "../api";
import { t } from "../i18n.js";

/* Sauvegardes et restauration (administrateur). La restauration exige une confirmation écrite,
   est préparée, puis appliquée au prochain redémarrage. L'ancienne base est conservée. */
export default function BackupCard() {
  const [list, setList] = useState([]);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");
  const [open, setOpen] = useState(false);
  const load = () => api.get("/admin/backups").then((r) => setList(r.data)).catch((e) => setErr(errorMessage(e)));
  useEffect(() => { if (open) load(); }, [open]);

  const verify = (name) => {
    setMsg(""); setErr("");
    api.post(`/admin/backups/${name}/verifier`)
      .then((r) => setMsg(`${t("bk_verified")} : ${r.data.count} ${t("bk_files")}`))
      .catch((e) => setErr(errorMessage(e)));
  };
  const restore = (name) => {
    setMsg(""); setErr("");
    const typed = window.prompt(`${t("bk_confirm_text")} "RESTAURER"`);
    if (typed === null) return;
    api.post(`/admin/backups/${name}/restaurer`, { confirm: typed })
      .then((r) => setMsg(r.data.message))
      .catch((e) => setErr(errorMessage(e)));
  };

  return (
    <div className="card">
      <div className="row" style={{ justifyContent: "space-between" }}>
        <h3>{t("bk_title")}</h3>
        <button type="button" className="btn-outline" onClick={() => setOpen(!open)}>{open ? t("au_hide") : t("au_show")}</button>
      </div>
      {open && <p className="muted small">{t("bk_help")}</p>}
      {open && list.length === 0 && !err && <p className="muted small">{t("bk_none")}</p>}
      {open && list.map((b) => (
        <div key={b.name} className="bk-row">
          <span>{b.name}</span>
          <span className="muted small">{Math.round(b.size / 1024)} Ko</span>
          <button type="button" className="link" onClick={() => verify(b.name)}>{t("bk_verify")}</button>
          <button type="button" className="link" onClick={() => restore(b.name)}>{t("bk_restore")}</button>
        </div>
      ))}
      {msg && <p className="info">{msg}</p>}
      {err && <p className="error">{err}</p>}
    </div>
  );
}
