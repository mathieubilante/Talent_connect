/* Propositions pour les champs de profil, dans la langue choisie. Une saisie libre reste possible. */
import { getLang } from "../i18n.js";

const DATA = {
  fr: {
    schools: ["École Nationale Polytechnique (ENP)", "Université de Lomé", "Université de Kara",
      "Institut Africain d'Informatique (IAI)", "IUT de Lomé", "Institut Universitaire de Technologie",
      "Lycée", "Centre de formation professionnelle"],
    activities: ["Étudiant(e)", "Développeur / Développeuse", "Comptable", "Enseignant(e)",
      "Infirmier / Infirmière", "Commerçant(e)", "Designer", "Chef de projet", "Marketing / Communication",
      "Chercheur / Chercheuse", "Agriculteur / Agricultrice", "Demandeur d'emploi"],
    skills: ["python", "sql", "javascript", "react", "fastapi", "excel", "comptabilité", "marketing",
      "gestion de projet", "communication", "anglais", "français", "arabe", "design graphique",
      "service client", "vente", "logistique", "rédaction"],
  },
  en: {
    schools: ["National Polytechnic School (ENP)", "University of Lomé", "University of Kara",
      "African Institute of Informatics (IAI)", "IUT of Lomé", "University Institute of Technology",
      "High school", "Vocational training centre"],
    activities: ["Student", "Software developer", "Accountant", "Teacher", "Nurse", "Trader",
      "Designer", "Project manager", "Marketing / Communication", "Researcher",
      "Farmer", "Job seeker"],
    skills: ["python", "sql", "javascript", "react", "fastapi", "excel", "accounting", "marketing",
      "project management", "communication", "english", "french", "arabic", "graphic design",
      "customer service", "sales", "logistics", "writing"],
  },
  ar: {
    schools: ["المدرسة الوطنية متعددة التقنيات (ENP)", "جامعة لومي", "جامعة كارا",
      "المعهد الأفريقي للمعلوماتية (IAI)", "المعهد الجامعي للتكنولوجيا بلومي", "المعهد الجامعي للتكنولوجيا",
      "ثانوية", "مركز التكوين المهني"],
    activities: ["طالب / طالبة", "مطور برمجيات", "محاسب", "أستاذ / أستاذة", "ممرض / ممرضة", "تاجر",
      "مصمم", "مدير مشروع", "تسويق / اتصال", "باحث / باحثة", "مزارع / مزارعة", "باحث عن عمل"],
    skills: ["python", "sql", "javascript", "react", "fastapi", "excel", "محاسبة", "تسويق",
      "إدارة المشاريع", "التواصل", "الإنجليزية", "الفرنسية", "العربية", "التصميم الجرافيكي",
      "خدمة العملاء", "البيع", "اللوجستيك", "الكتابة"],
  },
};

const current = () => DATA[getLang()] || DATA.fr;
export const schoolsList = () => current().schools;
export const activitiesList = () => current().activities;
export const skillsList = () => current().skills;
