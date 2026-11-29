# Outils personnels

Skills qu'un membre veut dans tous ses dépôts sans les mettre dans les dépôts
d'équipe. Un agent est un fichier, qu'une jonction ne relie pas : non traité
ici. Une seule copie, ici, suivie par Git ; `~/.claude/skills/<nom>`
pointe vers elle.

## Liste

| Outil | Source | Version | Lien |
|---|---|---|---|
| <à adapter : un outil par ligne> | kit (`modeles/…`), ou écrit ici | commit du kit d'où vient la copie | `~/.claude/skills/<nom>` |

## Lier un outil

- Claude Code charge un skill personnel depuis `~/.claude/skills/<nom>/`, dans
  tous les projets du poste. Ce dossier peut être un lien symbolique vers un autre
  dossier (documentation de Claude Code, « Choose where skills load »).
- Sous Windows, un lien symbolique demande les droits d'administrateur ou le mode
  développeur. Une jonction n'en demande pas
  (`New-Item -ItemType Junction -Path "$HOME\.claude\skills\<nom>" -Target "<accueil>\outils\skills\<nom>"`),
  mais la documentation ne la cite pas. Essayée le 29/11/2026 sur le premier
  poste qui a un accueil : un skill d'essai lié par une jonction a été chargé et
  lancé dans une session ouverte dans l'accueil. Si elle n'était pas suivie sur un
  autre poste : une copie simple dans `~/.claude`, et une comparaison qui signale
  l'écart.
- Un skill personnel l'emporte sur le skill du projet du même nom ; pour les
  agents, c'est l'inverse (documentation de Claude Code). Une copie personnelle en
  retard s'applique donc dans tous les dépôts : la tenir à jour.
- Ne pas lier directement au dossier du kit : son contenu change avec la branche
  en cours.

## Tenir les copies à jour

Une copie d'un outil du kit note sa source et le commit du kit d'où elle vient.
Pour savoir de quel côté les choses ont changé, comparer trois états : la copie,
le kit à ce commit, et le kit sur `main`.

| Copie | Kit depuis le commit noté | Ce qu'on fait |
|---|---|---|
| inchangée | inchangé | rien |
| inchangée | changé | mettre la copie à jour, noter le nouveau commit |
| changée | inchangé | faire remonter l'amélioration au kit (`README.md`) |
| changée | changé | fusionner à la main |
