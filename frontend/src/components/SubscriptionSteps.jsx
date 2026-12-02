import { t } from "../i18n.js";

/* Étapes pour s'abonner, selon le statut du compte. Ce qui est fait, ce qui est en cours, ce qui reste. */
export default function SubscriptionSteps({ status }) {
  const order = { pending: 1, validated: 2, active: 3 };
  const reached = order[status] || 0;   // 1 = documents à envoyer, 2 = validation en attente, 3 = validé
  const steps = [
    { label: t("bs_1"), done: reached >= 1 },
    { label: t("bs_2"), done: reached >= 2, current: status === "pending" },
    { label: t("bs_3"), done: reached >= 2, current: status === "pending" ? false : status === "validated" ? false : false },
    { label: t("bs_4"), done: reached >= 3, current: status === "validated" },
  ];
  // Étape courante : documents (pending) ou validation (en attente côté administration)
  if (status === "pending") steps[1].current = true;
  return (
    <div className="steps-box">
      <h4>{t("bs_title")}</h4>
      <ol className="steps">
        {steps.map((s, i) => (
          <li key={i} className={s.done ? "done" : s.current ? "current" : ""}>
            <span className="step-mark">{s.done ? "✓" : s.current ? "▶" : "○"}</span> {s.label}
          </li>
        ))}
      </ol>
    </div>
  );
}
