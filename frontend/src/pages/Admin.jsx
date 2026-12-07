import { useEffect, useState } from "react";
import api, { downloadDocument, errorMessage } from "../api";
import { t } from "../i18n.js";
import AuditCard from "../components/AuditCard.jsx";
import BackupCard from "../components/BackupCard.jsx";

const LABELS = { recue: t("ad_received"), preselectionnee: t("ad_preselected"), entretien: t("ad_interviews"), acceptee: t("ad_accepted"), refusee: t("ad_refused_plural") };

export default function Admin() {
  const [stats, setStats] = useState(null);
  const [users, setUsers] = useState([]);
  const [accounts, setAccounts] = useState([]);
  const [kyc, setKyc] = useState([]);
  const [notice, setNotice] = useState("");
  const [billing, setBilling] = useState(null);
  const [sec, setSec] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => {
    Promise.all([api.get("/admin/stats"), api.get("/admin/users"), api.get("/admin/accounts"), api.get("/admin/kyc"), api.get("/admin/billing"), api.get("/admin/security")])
      .then(([s, u, a, k, b, c]) => { setStats(s.data); setUsers(u.data); setAccounts(a.data); setKyc(k.data); setBilling(b.data); setSec(c.data); })
      .catch((e) => setError(errorMessage(e)));
  }, []);

  const reloadKyc = async () => {
    setKyc((await api.get("/admin/kyc")).data);
    setAccounts((await api.get("/admin/accounts")).data);
  };
  const reviewDoc = async (id, decision) => {
    const note = decision === "rejected" ? window.prompt(t("ad_reason_required")) : "";
    if (decision === "rejected" && !note) return;
    try { await api.post(`/admin/kyc/documents/${id}/review`, { decision, note }); setNotice(decision === "approved" ? t("ad_msg_doc_validated") : t("ad_msg_doc_rejected")); await reloadKyc(); }
    catch (e) { setNotice(errorMessage(e)); }
  };
  const decide = async (userId, decision) => {
    const reason = decision === "reject" ? window.prompt(t("ad_account_reason_required")) : "";
    if (decision === "reject" && !reason) return;
    try { await api.post(`/admin/kyc/users/${userId}/decision`, { decision, reason }); setNotice(decision === "validate" ? t("ad_msg_account_validated") : t("ad_msg_account_rejected")); await reloadKyc(); }
    catch (e) { setNotice(errorMessage(e)); }
  };
  const unlock = async (identifier) => {
    try { await api.post("/admin/security/unlock", { identifier }); setNotice(`Compte « ${identifier} » débloqué ✓`); setSec((await api.get("/admin/security")).data); }
    catch (e) { setNotice(errorMessage(e)); }
  };
  const changeStatus = async (id, status) => {
    const reason = status === "rejected" ? window.prompt(t("ad_reason")) || "" : "";
    await api.patch(`/admin/accounts/${id}/status`, { status, reason });
    setAccounts((await api.get("/admin/accounts")).data);
  };

  if (error) return <p className="error">{error}</p>;
  if (!stats) return <p className="muted">{t("ac_loading")}</p>;
  const maxStatus = Math.max(1, ...Object.values(stats.applications_by_status));
  const maxSkill = Math.max(1, ...stats.top_skills.map((s) => s.count));

  return (
    <>
      <h2>📊 Administration</h2>
      <AuditCard />
      <BackupCard />
      <div className="kpis">
        <div className="card kpi"><b>{stats.users}</b><span>{t("ad_users")}</span></div>
        <div className="card kpi"><b>{stats.offers_active}</b><span>{t("co_kpi_active")}</span></div>
        <div className="card kpi"><b>{stats.applications}</b><span>{t("ad_applications")}</span></div>
        <div className="card kpi"><b>{stats.average_match_score}%</b><span>{t("co_kpi_match")}</span></div>
      </div>
      <div className="grid2">
        <div className="card"><h3>{t("ad_status_chart")}</h3>
          {Object.entries(stats.applications_by_status).map(([k, n]) => (
            <div className="hbar" key={k}><span>{LABELS[k]}</span>
              <div className="bar"><div className="fill bon" style={{ width: `${(n / maxStatus) * 100}%` }} /></div><b>{n}</b></div>))}
        </div>
        <div className="card"><h3>{t("ad_top_skills")}</h3>
          {stats.top_skills.length === 0 && <p className="muted">{t("ad_no_data")}</p>}
          {stats.top_skills.map((s) => (
            <div className="hbar" key={s.skill}><span>{s.skill}</span>
              <div className="bar"><div className="fill excellent" style={{ width: `${(s.count / maxSkill) * 100}%` }} /></div><b>{s.count}</b></div>))}
        </div>
      </div>
      <div className="card"><h3>{t("ad_distribution")}</h3>
        <p>👤 {stats.candidates} candidats · 🏢 {stats.companies} entreprises · 🎓 {stats.offers_stage} offres de stage · 💼 {stats.offers_emploi} offres d'emploi</p></div>
      <div className="card"><h3>{t("ad_accounts_note")}</h3>
        <div className="scroll"><table><thead><tr><th>{t("ad_email")}</th><th>{t("ad_role")}</th><th>{t("bi_status")}</th></tr></thead>
          <tbody>{accounts.map((a) => <tr key={a.user_id}><td>{a.email}</td><td>{a.role}</td>
            <td><select aria-label={t("bi_status")} value={a.status} onChange={(e) => changeStatus(a.user_id, e.target.value)}>
              <option value="pending">{t("bi_pending")}</option><option value="validated">{t("kc_validated")}</option>
              <option value="active">{t("bi_active")}</option><option value="rejected">{t("kc_refused")}</option></select></td></tr>)}</tbody></table></div></div>
      <div className="card"><h3>{t("ad_kyc_review")}</h3>
        {notice && <p className="info">{notice}</p>}
        {kyc.length === 0 && <p className="muted">{t("ad_no_doc")}</p>}
        {kyc.map((k) => (
          <div key={k.user_id} style={{ borderTop: "1px solid #edf1f5", padding: "12px 0" }}>
            <div className="row">
              <div><b>{k.email}</b> <span className="muted small">({k.role === "company" ? "entreprise" : "candidat"})</span></div>
              <div className="row gap">
                <span className={k.complete ? "tag st-acceptee" : "tag stage"}>{k.uploaded_count}/{k.required_count} {k.complete ? "complet" : "incomplet"}</span>
                <span className={`tag ${k.account_status === "validated" || k.account_status === "active" ? "st-acceptee" : k.account_status === "rejected" ? "st-refusee" : ""}`}>
                  {k.account_status_label}</span>
                {k.pending_review > 0 && <span className="tag st-preselectionnee">{k.pending_review} à examiner</span>}
              </div>
            </div>
            {k.documents.map((d) => (
              <div className="row" key={d.id} style={{ padding: "6px 0" }}>
                <span>📎 {d.label}
                  <span className={d.status === "approved" ? "tag st-acceptee" : d.status === "rejected" ? "tag st-refusee" : "tag st-preselectionnee"} style={{ marginLeft: 8 }}>
                    {d.status === "approved" ? t("kc_validated") : d.status === "rejected" ? t("kc_refused") : t("ad_pending_review")}</span>
                  {d.review_note && <span className="muted small"> · {d.review_note}</span>}</span>
                <span className="row gap">
                  <button className="link" onClick={() => downloadDocument(d.id, d.original_name).catch((e) => setNotice(errorMessage(e)))}>{t("kc_download")}</button>
                  {d.status === "submitted" && (<>
                    <button className="btn" style={{ padding: "5px 12px" }} onClick={() => reviewDoc(d.id, "approved")}>{t("ad_validate")}</button>
                    <button className="btn-danger" onClick={() => reviewDoc(d.id, "rejected")}>{t("ad_refuse")}</button></>)}
                </span>
              </div>))}
            {k.account_status === "pending" && (
              <div className="row end gap">
                <button className="btn" disabled={!k.can_validate} title={k.can_validate ? "" : t("ad_docs_must_validate")}
                        onClick={() => decide(k.user_id, "validate")}>✔ Valider le compte</button>
                <button className="btn-danger" onClick={() => decide(k.user_id, "reject")}>✖ Refuser le compte</button>
              </div>)}
          </div>))}
      </div>
      {billing && (
        <div className="card"><h3>💳 Abonnements et paiements</h3>
          <div className="kpis">
            <div className="card kpi"><b>{new Intl.NumberFormat("fr-FR").format(billing.total_paid)}</b><span>{t("ad_fcfa")}</span></div>
            <div className="card kpi"><b>{billing.paid_count}</b><span>{t("ad_payments_ok")}</span></div>
            <div className="card kpi"><b>{billing.active_subscriptions}</b><span>{t("ad_active_subs")}</span></div>
          </div>
          {billing.by_plan.map((p) => <p key={p.plan} className="muted">{p.plan} : {p.count} paiement(s) · {new Intl.NumberFormat("fr-FR").format(p.amount)} FCFA</p>)}
          <div className="scroll"><table><thead><tr><th>{t("bi_date")}</th><th>{t("ad_client")}</th><th>{t("bi_amount")}</th><th>{t("bi_status")}</th><th>{t("bi_receipt")}</th></tr></thead>
            <tbody>{billing.payments.map((p) => <tr key={p.id}><td>{new Date(p.created_at + "Z").toLocaleString("fr-FR")}</td><td>{p.email}</td>
              <td>{new Intl.NumberFormat("fr-FR").format(p.amount)} {p.currency}</td><td>{p.status}</td><td>{p.receipt_number || "—"}</td></tr>)}</tbody></table></div>
        </div>
      )}
      {sec && (
        <div className="card"><h3>🔐 Sécurité</h3>
          <p className="muted">{sec.failed_last_24h} tentative(s) de connexion échouée(s) sur 24 h · canaux : e-mail {sec.providers.email}, SMS {sec.providers.sms}, WhatsApp {sec.providers.whatsapp}, Telegram {sec.providers.telegram}</p>
          {sec.locked.length > 0 && <>
            <h4>{t("ad_locked")}</h4>
            {sec.locked.map((l) => (
              <div className="row" key={l.identifier}><span>{l.identifier} · {l.failures} échecs · encore {Math.ceil(l.remaining_seconds / 60)} min</span>
                <button className="btn" style={{ padding: "5px 12px" }} onClick={() => unlock(l.identifier)}>{t("ad_unlock")}</button></div>))}
          </>}
          <h4>{t("ad_last_alerts")}</h4>
          {sec.alerts.length === 0 && <p className="muted">{t("ad_no_alert")}</p>}
          <div className="scroll"><table><thead><tr><th>{t("bi_date")}</th><th>{t("ad_account")}</th><th>{t("ad_alert")}</th><th>{t("ad_channels")}</th></tr></thead>
            <tbody>{sec.alerts.map((a) => <tr key={a.id}><td>{new Date(a.created_at + "Z").toLocaleString("fr-FR")}</td><td>{a.email}</td><td>{a.icon} {a.title}</td><td>{a.channels}</td></tr>)}</tbody></table></div>
        </div>
      )}
      <div className="card"><h3>{t("ad_recent_users")}</h3>
        <div className="scroll"><table><thead><tr><th>ID</th><th>{t("ad_email")}</th><th>{t("ad_role")}</th><th>{t("ad_signup")}</th></tr></thead>
          <tbody>{users.map((u) => <tr key={u.id}><td>{u.id}</td><td>{u.email}</td><td>{u.role}</td>
            <td>{u.created_at ? new Date(u.created_at).toLocaleDateString("fr-FR") : ""}</td></tr>)}</tbody></table></div></div>
    </>
  );
}
