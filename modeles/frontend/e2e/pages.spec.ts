// Chaque page, à chaque taille d'écran (projets de playwright.config.ts), montre
// son titre, ne présente aucune violation d'accessibilité détectée par axe, et
// laisse une capture (skill verifier-dans-l-application). Le premier Tab mène au
// lien d'évitement. La fausse API (fakeApi.ts) simule une personne connectée.
//
// <à adapter : pages du projet et leur titre principal (h1) ; libellé du lien
// d'évitement.>
import { expect, test } from "@playwright/test";

import { expectNoAxeViolations } from "./axe.ts";
import { fakeApi, USER } from "./fakeApi.ts";
import { capture, heading } from "./screens.ts";

const SCREENS = [
  { path: "/", name: "accueil", title: "Accueil" },
  { path: "/adresse-inconnue", name: "introuvable", title: "Page introuvable" },
] as const;

test.beforeEach(async ({ page }) => {
  await fakeApi(page, { user: USER });
});

for (const screen of SCREENS) {
  test(`${screen.name} : titre, accessibilité, capture`, async ({
    page,
  }, testInfo) => {
    await page.goto(screen.path);
    await expect(heading(page, screen.title)).toBeVisible();

    await expectNoAxeViolations(page);

    await capture(page, testInfo, screen.name);
  });
}

test("le premier Tab mène au lien « Aller au contenu »", async ({ page }) => {
  await page.goto("/");
  await expect(heading(page, "Accueil")).toBeVisible();
  await page.keyboard.press("Tab");
  await expect(
    page.getByRole("link", { name: "Aller au contenu" }),
  ).toBeFocused();
});
