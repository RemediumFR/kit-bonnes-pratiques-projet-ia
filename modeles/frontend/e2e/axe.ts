// Contrôle d'accessibilité commun aux vérifications : axe, règles WCAG 2.0 à 2.2,
// niveaux A et AA (skill verifier-dans-l-application).
import { AxeBuilder } from "@axe-core/playwright";
import { expect, type Page } from "@playwright/test";

/** Règles contrôlées par axe : WCAG 2.0 à 2.2, niveaux A et AA. */
const WCAG_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"];

/** Aucune violation ; sinon, une ligne par règle enfreinte, qui dit quoi corriger. */
export async function expectNoAxeViolations(page: Page): Promise<void> {
  const results = await new AxeBuilder({ page }).withTags(WCAG_TAGS).analyze();
  expect(
    results.violations.map(
      (violation) =>
        `${violation.id} (${String(violation.nodes.length)} élément(s)) : ${violation.help}`,
    ),
  ).toEqual([]);
}
