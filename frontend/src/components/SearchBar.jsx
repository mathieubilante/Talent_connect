import { useState } from "react";
import { t } from "../i18n.js";

export default function SearchBar({ initial = {}, onSearch, big = false }) {
  const [q, setQ] = useState(initial.q || "");
  const [location, setLocation] = useState(initial.location || "");
  const [offerType, setOfferType] = useState(initial.offer_type || "");

  const submit = (e) => {
    e.preventDefault();
    onSearch({ q: q.trim(), location: location.trim(), offer_type: offerType });
  };

  return (
    <form className={`searchbar ${big ? "big" : ""}`} onSubmit={submit}>
      <div className="sfield"><span>🔍</span>
        <input placeholder={t("sb_q")} aria-label={t("sb_q")} value={q} onChange={(e) => setQ(e.target.value)} />
      </div>
      <div className="sfield"><span>📍</span>
        <input placeholder={t("sb_city")} aria-label={t("sb_city")} value={location} onChange={(e) => setLocation(e.target.value)} />
      </div>
      <div className="sfield narrow">
        <select aria-label={t("sb_type")} value={offerType} onChange={(e) => setOfferType(e.target.value)}>
          <option value="">{t("sb_type")}</option>
          <option value="emploi">Emploi</option>
          <option value="stage">Stage</option>
        </select>
      </div>
      <button className="btn" type="submit">Rechercher</button>
    </form>
  );
}
