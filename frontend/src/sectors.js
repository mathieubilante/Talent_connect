import { t } from "./i18n.js";

/* Libellé affiché d'un secteur. La valeur d'origine (en français) reste utilisée pour la recherche. */
const KEYS = {
  "Technologie": "sec_technologie",
  "Finance": "sec_finance",
  "Agriculture": "sec_agriculture",
  "Marketing": "sec_marketing",
  "Santé": "sec_sante",
  "Éducation": "sec_education",
};

export function sectorLabel(name) {
  return KEYS[name] ? t(KEYS[name]) : name;
}
