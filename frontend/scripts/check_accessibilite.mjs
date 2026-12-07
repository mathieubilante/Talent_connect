// Contrôle d'accessibilité statique : images sans texte alternatif, champs sans étiquette, boutons sans nom.
// Usage : node scripts/check_accessibilite.mjs
import fs from "node:fs";
import path from "node:path";

const root = "src";
const problems = [];

function walk(dir, out = []) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) walk(full, out);
    else if (/\.jsx$/.test(entry.name)) out.push(full);
  }
  return out;
}

for (const file of walk(root)) {
  const text = fs.readFileSync(file, "utf8");
  const lines = text.split("\n");
  lines.forEach((line, i) => {
    const where = `${file}:${i + 1}`;
    // Image sans texte alternatif
    if (/<img\b/.test(line) && !/\balt=/.test(line)) problems.push(`${where} : image sans texte alternatif (alt)`);
    // Champ de saisie sans étiquette (ni aria-label, ni aria-labelledby, ni placeholder seul)
    if (/<(input|select|textarea)\b/.test(line) && !/type="(hidden|checkbox|radio|submit|button)"/.test(line) && !/aria-hidden="true"/.test(line)) {
      const labelled = /aria-label|aria-labelledby|\bid=/.test(line);
      const inLabel = /<label/.test(line) || /<\/label>/.test(line);
      if (!labelled && !inLabel && !/\bstyle=\{\{\s*display/.test(line)) {
        // Champ dans un bloc <label> sur plusieurs lignes : on regarde les 3 lignes précédentes
        const before = lines.slice(Math.max(0, i - 3), i).join(" ");
        if (!/<label\b/.test(before)) problems.push(`${where} : champ de saisie sans étiquette`);
      }
    }
    // Bouton icône sans nom accessible
    if (/<button\b[^>]*>\s*(✕|✖|×|☰|⋮|🔔|⚙️)\s*<\/button>/.test(line) && !/aria-label|title=/.test(line)) {
      problems.push(`${where} : bouton icône sans nom accessible (aria-label)`);
    }
  });
}

if (problems.length) {
  console.log(problems.join("\n"));
  console.log(`\n${problems.length} point(s) à corriger.`);
  process.exit(1);
}
console.log("Accessibilité : aucun problème détecté par le contrôle statique.");
