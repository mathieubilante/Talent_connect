import { useEffect, useState } from "react";
import api, { errorMessage } from "../api";
import { t } from "../i18n.js";

/* Journal d'audit (administrateur) : qui a fait quoi, et quand. Lecture seule. */
const LABELS = {
  examen_document: "au_act_document",
  decision_compte: "au_act_account",
  paiement_simule: "au_act_payment",
  deblocage: "au_act_unlock",
  export_offres: "au_act_export",
  export_candidatures: "au_act_export",
  mot_de_passe_reinitialise: "au_act_password",
};

export default function AuditCard() {
  const [rows, setRows] = useState([]);
  const [error, setError] = useState("");
  const [open, setOpen] = useState(false);
  useEffect(() => {
    if (!open) return;
    api.get("/admin/audit").then((r) => setRows(r.data)).catch((e) => setError(errorMessage(e)));
  }, [open]);
  return (
    <div className="card">
      <div className="row" style={{ justifyContent: "space-between" }}>
        <h3>{t("au_title")}</h3>
        <button type="button" className="btn-outline" onClick={() => setOpen(!open)}>{open ? t("au_hide") : t("au_show")}</button>
      </div>
      {open && error && <p className="error">{error}</p>}
      {open && !error && rows.length === 0 && <p className="muted small">{t("au_empty")}</p>}
      {open && rows.length > 0 && (
        <div className="scroll">
          <table>
            <thead><tr><th>{t("au_when")}</th><th>{t("au_who")}</th><th>{t("au_action")}</th><th>{t("au_target")}</th><th>{t("au_details")}</th></tr></thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id}>
                  <td>{r.created_at ? new Date(r.created_at).toLocaleString() : ""}</td>
                  <td>{r.actor_id ?? "—"}</td>
                  <td>{LABELS[r.action] ? t(LABELS[r.action]) : r.action}</td>
                  <td>{r.target}</td>
                  <td className="small">{r.details}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
