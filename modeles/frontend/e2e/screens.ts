// Aides communes aux vérifications d'écran : le titre principal d'une page, la
// capture rangée par taille d'écran (test-results/captures/<taille>/<nom>.png,
// ignorée par Git, jointe par la CI ; skill verifier-dans-l-application), et
// la connexion. Données fictives uniquement.
//
// <à adapter : libellés du formulaire de connexion du projet.>
import type { Locator, Page, TestInfo } from "@playwright/test";

import { USER } from "./fakeApi.ts";

/** Mot de passe fictif saisi à la connexion (la fausse API l'accepte). */
export const PASSWORD = "mot-de-passe-fictif";

/** Le titre principal (h1) de la page. */
export function heading(page: Page, name: string): Locator {
  return page.getByRole("heading", { level: 1, name });
}

/** Capture de la page entière, rangée par taille d'écran (projet Playwright). */
export async function capture(
  page: Page,
  testInfo: TestInfo,
  name: string,
): Promise<void> {
  await page.screenshot({
    path: `test-results/captures/${testInfo.project.name}/${name}.png`,
    fullPage: true,
  });
}

/** Remplit et envoie le formulaire de connexion (écran de connexion, ou
 * fenêtre de reconnexion). */
export async function signIn(scope: Page | Locator): Promise<void> {
  await scope.getByLabel("Email").fill(USER.email);
  await scope.getByLabel("Mot de passe").fill(PASSWORD);
  await scope.getByRole("button", { name: "Se connecter" }).click();
}
