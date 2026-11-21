// Vérifie le CSS construit (dist/assets/) : aucune valeur ni variante arbitraire
// de Tailwind (`p-[20px]`, `bg-[#7c3aed]`, `data-[open]:…`, `p-(--variable)`),
// où qu'elle soit écrite dans le code : attribut `className`, variable, table de
// variantes. Tailwind échappe ces caractères dans le nom de la classe (`\[`,
// `\(`) ; aucune classe du système de design n'en contient.
// Complète la règle eslint, qui ne voit que l'attribut `className`. Lancé par
// `npm run build`, après Vite. Propre à Tailwind CSS 4 avec ses valeurs par
// défaut effacées (système de design) : le retirer, avec sa mention dans
// package.json (« build »), si le projet n'utilise pas Tailwind.
// `console` et `process` sont importés : eslint ne suppose aucun objet global de
// Node dans les fichiers .js (pas de dépendance `globals`).
import console from "node:console";
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import process from "node:process";

import { compile } from "tailwindcss";

const assetsDir = join(import.meta.dirname, "..", "dist", "assets");
const cssFiles = readdirSync(assetsDir).filter((name) => name.endsWith(".css"));

if (cssFiles.length === 0) {
  console.error(
    `Aucun fichier CSS dans ${assetsDir} : lancer d'abord vite build.`,
  );
  process.exit(1);
}

// Un nom de classe (caractères échappés compris) qui contient `\[` ou `\(`. Le
// nom s'arrête au premier caractère non échappé qui ouvre la suite du
// sélecteur (`:hover`, `[data-open]`, `.autre`, `>`...).
const NAME_CHAR = String.raw`(?:[^\s{},\\:[\]>+~.()]|\\.)`;
const ARBITRARY_CLASS = new RegExp(
  String.raw`\.(${NAME_CHAR}*\\[[(]${NAME_CHAR}*)`,
  "g",
);

// Sentinelle : la version installée de Tailwind produit trois classes
// arbitraires, que l'expression doit toutes reconnaître. Si Tailwind changeait
// sa façon d'écrire les crochets, le contrôle échouerait ici au lieu de passer
// sans rien dire. Limite : la minification de Vite (Lightning CSS) n'est pas
// rejouée ici.
const SENTINELS = ["p-[20px]", "data-[open]:p-1", "p-(--sentinelle)"];
const sample = (
  await compile("@theme { --spacing: 4px; } @tailwind utilities;")
).build(SENTINELS);
const recognised = new Set(
  [...sample.matchAll(ARBITRARY_CLASS)].map((match) =>
    match[1].replaceAll("\\", ""),
  ),
);
const missed = SENTINELS.filter((className) => !recognised.has(className));
if (missed.length > 0) {
  console.error(
    `Le contrôle ne reconnaît plus les classes arbitraires produites par Tailwind (${missed.join(", ")}) : mettre à jour ARBITRARY_CLASS.`,
  );
  process.exit(1);
}

const found = new Set();
for (const name of cssFiles) {
  const css = readFileSync(join(assetsDir, name), "utf8");
  for (const match of css.matchAll(ARBITRARY_CLASS)) {
    found.add(match[1].replaceAll("\\", ""));
  }
}

if (found.size > 0) {
  console.error(
    "Valeurs arbitraires de Tailwind refusées : utiliser une valeur du système de design (src/styles/index.css), ou l'y ajouter.",
  );
  for (const className of [...found].sort()) {
    console.error(`  ${className}`);
  }
  process.exit(1);
}

console.log(
  `Système de design respecté : aucune valeur arbitraire (${cssFiles.length} fichier(s) CSS vérifié(s)).`,
);
