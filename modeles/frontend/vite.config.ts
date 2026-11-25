// Configuration de Vite (serveur de développement, construction de l'interface)
// et de Vitest (tests unitaires, `npm test`).
// Documentation : https://vite.dev/config/ et https://vitest.dev/config/
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { loadEnv } from "vite";
import { defineConfig } from "vitest/config";

/**
 * Adresse du backend vers laquelle `npm run dev` relaie `/api`, lue dans le
 * `.env` de la racine du dépôt (`APP_PORT`, le port du backend) : interface et
 * API ont ainsi la même origine, ce qu'exigent des cookies `SameSite=Strict`.
 * Aucune adresse écrite en dur ; une variable absente fait refuser le
 * démarrage (CLAUDE.md).
 *
 * `loadEnv` reçoit le nom exact de la variable comme préfixe : il ne charge que
 * `APP_PORT`, jamais les secrets voisins (`APP_SECRET_KEY`, mots de passe de la
 * base), qu'un `--debug` afficherait. `".."` : `npm run` part toujours de
 * `frontend/`, et calculer le chemin depuis ce fichier demanderait les types de
 * Node, une dépendance de plus.
 *
 * <à adapter : nom de la variable du port du backend (.env.example) ; sans
 * module backend, retirer le relais (`proxy`) et cette fonction.>
 */
function backendAddress(mode: string): string {
  const port = loadEnv(mode, "..", "APP_PORT")["APP_PORT"];
  if (port === undefined || !/^\d+$/.test(port)) {
    throw new Error(
      "APP_PORT manquant ou invalide dans le .env de la racine du dépôt : " +
        "le relais de l'interface vers le backend en a besoin (voir .env.example).",
    );
  }
  return `http://127.0.0.1:${port}`;
}

export default defineConfig(({ command, mode, isPreview }) => ({
  plugins: [react(), tailwindcss()],
  server: {
    // Le serveur de développement n'écoute que sur ce poste, jamais sur le
    // réseau (CLAUDE.md : aucun serveur local accessible de l'extérieur).
    host: "127.0.0.1",
    // Échoue si le port est pris, plutôt que d'en choisir un autre en silence.
    strictPort: true,
    // Relais vers le backend, pour `npm run dev` seulement : ni la
    // construction, ni `vite preview` (Playwright), ni Vitest ne lisent .env.
    // `changeOrigin: false` : le backend reçoit l'en-tête Host de l'interface
    // (l'adresse ouverte dans le navigateur, port 5173), qui correspond à
    // l'en-tête Origin du navigateur ;
    // sinon Django refuse le jeton anti-falsification (origines différentes).
    ...(command === "serve" && isPreview !== true && mode !== "test"
      ? {
          proxy: {
            "/api": { target: backendAddress(mode), changeOrigin: false },
          },
        }
      : {}),
  },
  preview: {
    host: "127.0.0.1",
    strictPort: true,
  },
  test: {
    // Fonctions de l'interface, dans Node, sans navigateur simulé ; les écrans
    // se vérifient dans un vrai navigateur (Playwright, e2e/).
    include: ["src/**/*.test.ts"],
    environment: "node",
  },
}));
