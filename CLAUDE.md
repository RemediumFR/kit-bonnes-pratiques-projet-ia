# CLAUDE.md — kit de bonnes pratiques

Règles de Claude Code pour travailler dans ce dépôt, le kit lui-même. Ne pas
confondre avec `modeles/CLAUDE.md`, le modèle à copier dans un nouveau projet.

## Façon de répondre et de travailler

- Appliquer à ce dépôt la rubrique « Façon de travailler » de `modeles/CLAUDE.md`
  (plan validé avant toute modification, format des réponses, preuves, ce qui n'a
  pas été vérifié) : la lire au début de chaque conversation.
- Chaque réponse suit le guide ci-dessous, « Répondre à Claude Code » : ligne en
  italique, modèle Q1, Q2… vide en haut et rempli en bas, effort conseillé sous
  chaque bloc, sous-agents listés avec le dossier de leur trace, prochaine étape
  posée comme une question du modèle.

@modeles/docs/guide-prompting.md

## Règles propres au kit

- Le kit ne contient aucun nom propre du projet d'origine (nom, prénoms,
  logiciels repris, mots du métier) : recherche `git grep -n -i -E` avant chaque PR.
- Le projet d'origine est une source en lecture seule.
- `INVENTAIRE.md` dit d'où vient chaque partie et ce qui reste à faire : le mettre à
  jour (section 10) dans chaque PR de mise à jour.
- Après toute modification de `modeles/`, recompter les repères
  (`git grep -c "<à adapter" -- modeles`) et reporter le chiffre dans `LISEZMOI.md`.
- Aucun secret : gitleaks avant chaque PR.
- Commits et PR en français ; rien n'est envoyé ni ouvert sans accord explicite ;
  jamais de fusion par Claude.
