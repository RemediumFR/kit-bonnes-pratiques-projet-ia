// Vérifications de l'interface dans un vrai navigateur (skill
// verifier-dans-l-application) : chaque page aux trois tailles d'écran, avec un
// contrôle d'accessibilité (axe) et une capture. Lancées par `npm run e2e` sur le
// poste, et par la CI (job frontend), sur la version construite de l'interface.
// Documentation : https://playwright.dev/docs/test-configuration
import { defineConfig, devices } from "@playwright/test";

/** Port du serveur de vérification (`vite preview`), distinct de `npm run dev`. */
const PORT = 4173;

export default defineConfig({
  testDir: "e2e",
  // Traces des vérifications en échec ; les captures vont à part
  // (test-results/captures/, voir e2e/).
  outputDir: "test-results/playwright",
  fullyParallel: true,
  // Un `test.only` oublié ferait passer la suite en n'en lançant qu'une partie.
  forbidOnly: true,
  retries: 0,
  reporter: "list",
  use: {
    baseURL: `http://127.0.0.1:${String(PORT)}`,
    trace: "retain-on-failure",
  },
  // Les trois tailles du skill concevoir-un-ecran ; Chromium seul.
  projects: [
    {
      name: "grand-ecran",
      use: {
        ...devices["Desktop Chrome"],
        viewport: { width: 1280, height: 800 },
      },
    },
    {
      name: "tablette",
      use: {
        ...devices["Desktop Chrome"],
        viewport: { width: 768, height: 1024 },
      },
    },
    {
      name: "portable",
      use: {
        ...devices["Desktop Chrome"],
        viewport: { width: 375, height: 812 },
      },
    },
  ],
  // Serveur lancé et arrêté par Playwright : la version construite (`dist/`),
  // sur 127.0.0.1 seulement (vite.config.ts, `preview`).
  webServer: {
    command: `npx vite preview --port ${String(PORT)}`,
    url: `http://127.0.0.1:${String(PORT)}`,
    reuseExistingServer: false,
  },
});
