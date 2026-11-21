// Règles eslint de l'interface, commentées une à une ci-dessous.
// Une exception (`eslint-disable`) porte toujours un commentaire qui la justifie,
// et elle est signalée dans la PR (CLAUDE.md).
import js from "@eslint/js";
import reactHooks from "eslint-plugin-react-hooks";
import { defineConfig, globalIgnores } from "eslint/config";
import tseslint from "typescript-eslint";

const ARBITRARY_VALUE_MESSAGE =
  "Valeur arbitraire de Tailwind refusée : utiliser une valeur du système de design (src/styles/index.css), ou l'y ajouter.";

export default defineConfig([
  // Fichiers produits par des outils, jamais modifiés à la main : la
  // construction (dist), et les types et schémas zod de l'API générés par
  // Hey API (src/api/generated, vérifiés « à jour » par la CI et par le mode
  // strict de TypeScript, qui les couvre toujours).
  globalIgnores(["dist", "src/api/generated"]),

  {
    files: ["**/*.{ts,tsx}"],
    extends: [
      js.configs.recommended,
      // Ensemble le plus strict de typescript-eslint, avec les règles qui
      // s'appuient sur les types (d'où `projectService` ci-dessous).
      tseslint.configs.strictTypeChecked,
      // Règles des hooks de React (ordre des appels, dépendances).
      reactHooks.configs.flat.recommended,
    ],
    languageOptions: {
      parserOptions: {
        // Chaque fichier est vérifié avec le tsconfig qui l'inclut.
        projectService: true,
        tsconfigRootDir: import.meta.dirname,
      },
    },
    rules: {
      // Pas de `any` : déjà dans strictTypeChecked, avec les règles
      // `no-unsafe-*` qui refusent d'utiliser une valeur de type `any`.
      // Rappelé ici parce que CLAUDE.md l'exige.
      "@typescript-eslint/no-explicit-any": "error",

      // Pas de conversion forcée non vérifiée : `valeur as Type` est refusé
      // (seul `as const` reste permis). Une donnée d'un type incertain se
      // vérifie (condition, fonction de contrôle), elle ne s'affirme pas.
      "@typescript-eslint/consistent-type-assertions": [
        "error",
        { assertionStyle: "never" },
      ],
      // Même idée pour `valeur!` (« ce n'est sûrement pas null »).
      "@typescript-eslint/no-non-null-assertion": "error",

      // Cas exhaustifs : un `switch` sur une liste fermée de valeurs doit
      // traiter chacune d'elles ; un `default` ne suffit pas, pour qu'une
      // valeur ajoutée plus tard soit signalée partout où elle manque.
      "@typescript-eslint/switch-exhaustiveness-check": [
        "error",
        {
          considerDefaultExhaustiveForUnions: false,
          requireDefaultForNonUnion: true,
        },
      ],

      // Pas de `console.log` (ni autre `console.*`) dans le code livré : il
      // pourrait écrire des données personnelles dans la console du navigateur.
      "no-console": "error",

      // Propre à Tailwind (avec scripts/check-built-css.js) : retirer cette
      // règle si le projet ne l'utilise pas.
      // Pas de valeur arbitraire de Tailwind dans `className` (`p-[20px]`,
      // `bg-[#7c3aed]`, `[color:red]`, `p-(--une-variable)`) : elle
      // contournerait le système de design, dont les valeurs par défaut sont
      // effacées (src/styles/index.css). Vérifie aussi les textes passés à une
      // fonction dans l'attribut (`className={clsx("...")}`). Limite : une
      // classe définie hors de l'attribut (variable, cva) n'est pas vérifiée.
      "no-restricted-syntax": [
        "error",
        {
          selector:
            "JSXAttribute[name.name='className'] Literal[value=/\\[|-\\(/]",
          message: ARBITRARY_VALUE_MESSAGE,
        },
        {
          selector:
            "JSXAttribute[name.name='className'] TemplateElement[value.raw=/\\[|-\\(/]",
          message: ARBITRARY_VALUE_MESSAGE,
        },
      ],
    },
  },

  {
    // Fichiers JavaScript de configuration (ce fichier) : règles de base.
    // Les règles qui s'appuient sur les types ne visent que ts et tsx.
    files: ["**/*.js"],
    extends: [js.configs.recommended],
  },
]);
