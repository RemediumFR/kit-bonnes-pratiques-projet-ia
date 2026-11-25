// Génération des types et des schémas de vérification de l'API (Hey API), à
// partir du schéma écrit par le backend (`python manage.py export_openapi`,
// docs/architecture.md, « Schéma OpenAPI »). Lancée par `npm run api:generate`.
// Les fichiers produits (src/api/generated/) sont committés et ne se modifient
// jamais à la main ; la CI vérifie qu'ils sont à jour.
// Entrée locale seulement : Hey API contacte son registre en ligne pour une
// entrée de la forme « organisation/projet » ; le `./` en tête l'écarte.
import { defineConfig } from "@hey-api/openapi-ts";

export default defineConfig({
  input: "./openapi.json",
  output: "src/api/generated",
  // Les types de l'API, et un schéma zod par type pour vérifier chaque
  // réponse pendant l'exécution. Pas de client généré : il livrerait au
  // navigateur le code d'une préversion ; le projet écrit son propre client
  // de l'API, court (skill ecrire-du-typescript).
  plugins: ["@hey-api/typescript", "zod"],
});
