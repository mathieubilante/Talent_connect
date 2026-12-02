import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import api, { errorMessage } from "../api";
import { t } from "../i18n.js";
import SubscriptionSteps from "../components/SubscriptionSteps.jsx";

const fcfa = (n) => `${new Intl.NumberFormat("fr-FR").format(n)} FCFA`;
const STATUS = { paid: ["Payé", "tag st-acceptee"], failed: ["Échoué", "tag st-refusee"], pending: [t("bi_pending"), "tag st-preselectionnee"], cancelled: [t("bi_cancelled"), "tag"] };

export default function Billing() {
  const navigate = useNavigate();
  const [me, setMe] = useState(null);
  const [plans, setPlans] = useState(null);
  const [months, setMonths] = useState(3);
  const [checkout, setCheckout] = useState(null);
  const [method, setMethod] = useState("mobile");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const load = () => Promise.all([api.get("/billing/me"), api.get("/billing/plans")])
    .then(([m, p]) => { setMe(m.data); setPlans(p.data); })
    .catch((e) => setError(errorMessage(e)));
  useEffect(() => { load(); }, []);

  const choose = async (plan) => {
    setError(""); setBusy(true);
    try { setCheckout((await api.post("/billing/checkout", { plan_code: plan.code, months })).data); }
    catch (e) { setError(errorMessage(e)); }
    setBusy(false);
  };

  const pay = async (success) => {
    setBusy(true); setError("");
    try {
      await api.post(`/billing/payments/${checkout.payment_id}/simulate`, { outcome: success ? "success" : "failure", reason: success ? "" : t("bi_failed") });
      const id = checkout.payment_id;
      setCheckout(null);
      if (success) navigate(`/billing/receipt/${id}`);
      else { setError(t("bi_failed_text")); load(); }
    } catch (e) { setError(errorMessage(e)); }
    setBusy(false);
  };

  if (!me || !plans) return error ? <p className="error">{error}</p> : <p className="muted">{t("ac_loading")}</p>;
  const sub = me.subscription;
  const ws = me.workspace;

  return (
    <>
      <h2>💳 Abonnement</h2>
      {error && <p className="error">{error}</p>}

      {sub && (
        <div className="card">
          <div className="row"><h3>{sub.label}</h3><span className="tag st-acceptee">{t("bi_active")}</span></div>
          <p className="muted">Valable du {new Date(sub.starts_at + "Z").toLocaleDateString("fr-FR")} au <b>{new Date(sub.ends_at + "Z").toLocaleDateString("fr-FR")}</b></p>
        </div>
      )}
      {ws && (
        <div className="card">
          <h3>🏠 {ws.name}</h3>
          <p className="muted">{t("bi_space_ready")} : {t("bi_storage")} {ws.storage_mb} Mo{ws.max_active_offers ? `, ${t("bi_up_to")} ${ws.max_active_offers} ${t("co_kpi_active")}` : ""}.</p>
        </div>
      )}

      {!plans.can_checkout && (
        <div className="card">
          <SubscriptionSteps status={plans.account_status} />
          <h3>{t("bi_unavailable")}</h3>
          <p className="muted">{plans.reason}</p>
          {plans.account_status === "pending" && <Link to="/kyc" className="btn">{t("bi_send_docs")}</Link>}
        </div>
      )}

      {plans.can_checkout && (
        <>
          <p className="muted">{sub ? t("bi_renew_intro") : t("bi_intro")}</p>
          <div className="tabs">
            {[1, 3, 6, 12].map((m) => {
              const d = plans.plans[0]?.quotes.find((q) => q.months === m)?.discount_percent;
              return <button key={m} className={months === m ? "on" : ""} onClick={() => setMonths(m)}>{m} mois{d ? ` (−${d} %)` : ""}</button>;
            })}
          </div>
          <div className="plans">
            {plans.plans.map((plan) => {
              const q = plan.quotes.find((x) => x.months === months);
              return (
                <div className="card plan" key={plan.code}>
                  <h3>{plan.label}</h3>
                  <p className="price">{fcfa(q.total)} <small>pour {months} mois</small></p>
                  {q.discount_percent > 0 && <p className="muted small"><s>{fcfa(q.subtotal)}</s> · vous économisez {fcfa(q.discount_amount)}</p>}
                  <p className="muted small">soit {fcfa(plan.monthly)} par mois avant remise</p>
                  <ul className="plan-list">{plan.features.map((f) => <li key={f}>{f}</li>)}</ul>
                  <button className="btn full" disabled={busy} onClick={() => choose(plan)}>{sub ? t("bi_renew") : t("bi_choose")}</button>
                </div>
              );
            })}
          </div>
          <p className="muted small">{t("bi_prices_note")}</p>
        </>
      )}

      <div className="card">
        <h3>{t("bi_history")}</h3>
        {me.payments.length === 0 ? <p className="muted">{t("bi_no_payment")}</p> : (
          <div className="scroll"><table>
            <thead><tr><th>{t("bi_date")}</th><th>{t("bi_amount")}</th><th>{t("bi_status")}</th><th>{t("bi_receipt")}</th></tr></thead>
            <tbody>{me.payments.map((p) => (
              <tr key={p.id}><td>{new Date(p.created_at + "Z").toLocaleString("fr-FR")}</td><td>{fcfa(p.amount)}</td>
                <td><span className={STATUS[p.status]?.[1] || "tag"}>{STATUS[p.status]?.[0] || p.status}</span></td>
                <td>{p.status === "paid" ? <Link to={`/billing/receipt/${p.id}`} className="link">{p.receipt_number}</Link> : "—"}</td></tr>
            ))}</tbody>
          </table></div>
        )}
      </div>

      {checkout && (
        <div className="modal-back" onClick={() => !busy && setCheckout(null)}>
          <div className="modal" style={{ maxWidth: 440 }} onClick={(e) => e.stopPropagation()}>
            <h3>{t("bi_payment")}</h3>
            <p className="devcode">{t("bi_demo_money")}</p>
            <p><b>{checkout.quote.label}</b> · {checkout.quote.months} mois<br />
              Montant à payer : <b>{fcfa(checkout.amount)}</b><br /><span className="muted small">Référence : {checkout.provider_ref.slice(0, 12)}…</span></p>
            <div className="seg" style={{ marginBottom: 14 }}>
              <button className={method === "mobile" ? "on" : ""} onClick={() => setMethod("mobile")}>📱 Mobile Money</button>
              <button className={method === "card" ? "on" : ""} onClick={() => setMethod("card")}>💳 Carte</button>
            </div>
            <button className="btn full" disabled={busy} onClick={() => pay(true)}>{busy ? t("bi_processing") : `Payer ${fcfa(checkout.amount)}`}</button>
            <div className="row" style={{ marginTop: 8 }}>
              <button className="link" disabled={busy} onClick={() => pay(false)}>{t("bi_simulate_fail")}</button>
              <button className="link" disabled={busy} onClick={() => setCheckout(null)}>{t("bi_cancel")}</button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
