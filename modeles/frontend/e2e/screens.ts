// Aides communes aux vérifications d'écran : le titre principal d'une page, la
// capture rangée par taille d'écran (test-results/captures/<taille>/<nom>.png,
// ignorée par Git, jointe par la CI ; skill verifier-dans-l-application), les
// saisies de connexion, la fenêtre de reconnexion, et la lecture d'une fiche.
// Une aide qui sert à deux fichiers de vérifications vient ici, plutôt que
// d'être recopiée. Données fictives uniquement.
//
// <à adapter : libellés du formulaire de connexion, de la fenêtre de
// reconnexion et du changement de mot de passe du projet.>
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

/** La fenêtre de reconnexion d'une session expirée. */
export function expiredDialog(page: Page): Locator {
  return page.getByRole("dialog", { name: "Session expirée" });
}

/** Remplit le formulaire de connexion (écran de connexion, ou fenêtre de
 * reconnexion), sans l'envoyer. */
export async function fillLogin(scope: Page | Locator): Promise<void> {
  await scope.getByLabel("Email").fill(USER.email);
  await scope.getByLabel("Mot de passe").fill(PASSWORD);
}

/** Remplit et envoie le formulaire de connexion. */
export async function signIn(scope: Page | Locator): Promise<void> {
  await fillLogin(scope);
  await scope.getByRole("button", { name: "Se connecter" }).click();
}

/** Remplace le mot de passe provisoire par un nouveau, accepté. */
export async function changeProvisionalPassword(page: Page): Promise<void> {
  await page.getByLabel("Mot de passe provisoire").fill(PASSWORD);
  await page
    .getByLabel("Nouveau mot de passe", { exact: true })
    .fill("nouveau-fictif-solide");
  await page
    .getByLabel("Confirmation du nouveau mot de passe")
    .fill("nouveau-fictif-solide");
  await page
    .getByRole("button", { name: "Enregistrer le mot de passe" })
    .click();
}

/** Une rubrique d'une fiche (région nommée par son titre). */
export function recordSection(page: Page, title: string): Locator {
  return page.getByRole("region", { name: title });
}

/** La valeur affichée sous un libellé, dans une rubrique d'une fiche en
 * lecture (liste de descriptions `dt` et `dd`). Le libellé est lu comme une
 * expression régulière, comme dans le projet d'origine : un libellé qui
 * contient `(`, `.` ou `?` ne serait pas trouvé tel quel (limite connue,
 * `INVENTAIRE.md`, section 8). */
export function fieldValue(page: Page, title: string, label: string): Locator {
  return recordSection(page, title)
    .getByRole("term")
    .filter({ hasText: new RegExp(`^${label}$`) })
    .locator("xpath=following-sibling::dd[1]");
}
