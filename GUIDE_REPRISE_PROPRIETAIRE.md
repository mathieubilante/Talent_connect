# TalentConnect : guide de reprise (version 1.0)

Ce guide est destiné au propriétaire du projet. Il décrit ce qui est livré, ce qui doit être configuré avant une mise en service réelle, et ce qui reste à vérifier.

## 1. Ce qui est livré
- Inscription et connexion : mot de passe, code par e-mail ou téléphone, Google.
- Candidats : profil complet (photo, date de naissance, établissement, activité), consultation des offres, candidature (avec abonnement), messagerie avec le recruteur, notifications.
- Entreprises : publication d'offres (une à la main, ou import CSV, XLSX, JSON, XML), nombre de vues par offre, candidatures reçues, messagerie, recherche de talents.
- Administration : examen des documents d'identité, validation ou refus des comptes, paiements, sécurité.
- Trois langues : français, anglais, arabe (avec affichage de droite à gauche).
- Sécurité : sessions uniques, verrouillage après échecs, alertes, chiffrement des documents, sauvegarde chiffrée et restauration vérifiée, en-têtes HTTP de sécurité, HTTPS forcé.
- Pages légales (confidentialité, conditions), bandeau cookies, page 404, plan du site, robots.txt.

## 2. Ce qui est simulé ou désactivé par défaut
- **Paiement** : simulé. Aucun argent n'est encaissé. Un vrai fournisseur (Mobile Money ou carte) doit être contracté et branché.
- **E-mail réel** : non configuré. Les codes ne partent pas tant que l'envoi n'est pas branché (voir section 4).
- **SMS, WhatsApp, Telegram** : non configurés. Sans identifiants, les alertes sont seulement journalisées.
- **Téléphone à l'inscription** : masqué dans l'interface, car aucun fournisseur SMS n'est branché.
- **Mesure d'audience** : aucun service choisi. Rien n'est chargé sans accord.

## 3. Règles métier à connaître
- Un candidat peut voir les offres sans abonnement, mais il doit être **abonné pour postuler**.
- Après **14 jours** d'utilisation sans abonnement, les fonctions demandent un abonnement. Refuser déconnecte. La durée se règle avec la variable `TRIAL_DAYS`.
- Une entreprise non abonnée peut publier **3 offres actives** au maximum.
- Les documents d'identité doivent être validés par l'administration avant tout abonnement.

## 4. Variables à configurer sur l'hébergeur (Render)
Obligatoires pour la production :
- `ADMIN_PASSWORD` : mot de passe de l'administrateur (ne jamais garder celui du code).
- `SECRET_KEY` et `KYC_ENCRYPTION_KEY` : générées et conservées dans un endroit sûr.
- `DATA_ENCRYPTION_KEY` : clé des sauvegardes chiffrées. Sans elle, les sauvegardes sont illisibles.
- `CORS_ORIGINS` : l'adresse exacte du site.
- `DATABASE_URL` : une base PostgreSQL (pas SQLite).
- `OTP_DEV_MODE` = `false` en production.
- `SEED_DEMO_DATA` = `false` en production (les comptes de démonstration ont un mot de passe connu).

Pour l'e-mail réel (à faire quand vous le décidez) : `OTP_DELIVERY=smtp`, `BREVO_API_KEY`, `BREVO_SENDER_EMAIL`, `BREVO_SENDER_NAME`. L'hébergement gratuit bloque le SMTP classique : utilisez l'API Brevo.

Pour la démonstration **sans e-mail** : `OTP_DEV_MODE=true` affiche le code de vérification directement à l'écran. Réservé à la démonstration, à remettre sur `false` ensuite.

Optionnelles : `GOOGLE_CLIENT_ID` (connexion Google), `TWILIO_*` (SMS), `TELEGRAM_BOT_TOKEN`, `TRIAL_DAYS`.

## 5. Sécurité : à faire immédiatement
- Si un mot de passe d'application ou une clé API a été affiché dans un message ou une capture, **révoquez-le** et créez-en un nouveau.
- Supprimez les anciennes variables SMTP de Render si elles ne servent plus.
- Changez le mot de passe administrateur après la première connexion.

## 6. Vérifications avant la présentation
- Lancer `5_TESTER.bat` : 157 tests doivent passer.
- Lancer `npm run build` dans `frontend` : le build doit réussir.
- Tester sur téléphone et sur ordinateur, en français et en arabe.
- Faire relire l'arabe par une personne qui parle arabe.
- Compléter les textes juridiques (durées de conservation, droit applicable) et les faire relire par un juriste.
- Vérifier que Google affiche le bouton (l'application doit être publiée dans la console Google pour que tous les utilisateurs puissent s'en servir).

## 7. Mise en ligne
1. Pousser le code sur GitHub : `git push origin main`, depuis le dossier `TalentConnect`.
2. Render et Vercel redéploient automatiquement.
3. Vérifier `https://VOTRE-API/health` : la réponse doit être `{"status":"ok","database":"ok"}`.

## 8. Sauvegardes et clés
- **Rotation des clés** : `DATA_ENCRYPTION_KEYS` = `nouvelle:CLÉ_NOUVELLE,ancienne:CLÉ_ANCIENNE`. La **première** clé chiffre les nouvelles sauvegardes ; les anciennes restent lisibles tant qu'elles figurent dans la liste. Ne retirez une clé qu'après avoir vérifié qu'aucune sauvegarde ne l'utilise plus.
- **Important** : conservez toutes les clés, dans un endroit sûr et séparé. Une clé perdue rend les sauvegardes qui l'utilisent illisibles.
- **Automatique** : définir `BACKUP_ENABLED=true` (et `DATA_ENCRYPTION_KEY`). Une sauvegarde chiffrée est créée chaque nuit à l'heure `BACKUP_HOUR` (défaut 2 h), vérifiée immédiatement, et seules les `BACKUP_KEEP` plus récentes (défaut 7) sont conservées.
- **Limites** : sur un hébergement gratuit, le service peut être endormi (pas de sauvegarde pendant la nuit) et le disque peut être effacé à chaque mise en ligne. Pour une base PostgreSQL, utilisez aussi les sauvegardes de l'hébergeur de la base. Une sauvegarde hors de l'hébergeur reste à prévoir.
- Lancer `4_SAUVEGARDER.bat` régulièrement (nécessite `DATA_ENCRYPTION_KEY`).
- Tester une restauration avec `python -m tools.restore <dossier>` avant d'en avoir besoin.
