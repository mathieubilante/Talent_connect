import { skillsList } from "./suggestions.js";

/* Compétences : propositions cliquables. Un clic ajoute la compétence à la liste (sans doublon). */
export default function SkillPicker({ value, onChange }) {
  const current = value.split(",").map((s) => s.trim().toLowerCase()).filter(Boolean);
  const add = (skill) => {
    if (current.includes(skill)) return;
    onChange([...current, skill].join(", "));
  };
  return (
    <div className="skill-picker">
      {skillsList().map((s) => (
        <button key={s} type="button" className={`skill-chip ${current.includes(s) ? "on" : ""}`} onClick={() => add(s)}>
          {current.includes(s) ? "✓ " : "+ "}{s}
        </button>
      ))}
    </div>
  );
}
