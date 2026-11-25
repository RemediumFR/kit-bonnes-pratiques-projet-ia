# Points à valider par le responsable métier

Les décisions métier et réglementaires que seul <à adapter : prénom et rôle du
responsable métier> peut trancher. À lire avant de travailler sur une fonctionnalité
qui en dépend ; à compléter dès qu'une telle question apparaît.

Dernière mise à jour : JJ/MM/AAAA.

## Mode d'emploi

**Pour le responsable métier.** Répondre comme il est le plus simple : à l'oral, par
email, ou en annotant une copie. Sur GitHub, ce document s'affiche mis en forme.
« Plus tard » est une réponse acceptable : les points qui peuvent attendre sont
signalés comme tels.

**Pour l'équipe.**

- Une réponse reçue est reportée dans la colonne « Réponse », avec sa date et sa
  source (« JJ/MM/AAAA, à l'oral »). La décision qui en découle va dans le document
  thématique (`CLAUDE.md`, « Documentation du projet »), et la réponse y renvoie.
- Une ligne n'est jamais supprimée et un numéro n'est jamais réutilisé : le code et
  les PR citent les numéros.
- **En attendant une réponse**, le projet applique la proposition de la ligne quand
  le travail ne peut pas attendre. C'est le seul endroit où cette règle est écrite.
  Trois conditions :
  - le code concerné est isolé (une fonction, une liste ou un réglage dédié), pour
    pouvoir changer sans toucher au reste, et marqué par un commentaire
    `# EN ATTENTE <numéro>` (`# EN ATTENTE A1`). Un code qu'une réponse touchera
    sans qu'il tranche quoi que ce soit est marqué aussi ;
  - le point est inscrit dans le tableau « Ce que le code applique en attendant une
    réponse » ci-dessous, avec ce qu'une réponse différente changerait (code,
    migration, données déjà saisies) ;
  - la PR qui l'applique le signale (rubrique « Choix »).
  Une proposition qu'on ne peut pas appliquer sans risque (une obligation
  réglementaire, par exemple) n'est pas appliquée : le travail s'arrête et on le dit.
- **Quand la réponse arrive** : chercher `EN ATTENTE <numéro>` dans le code retrouve
  tout ce qui est à revoir. Une fois la réponse reportée dans le code, les marqueurs
  sont retirés et la colonne « Tranché le » du tableau est remplie ; la ligne reste.
- Une nouvelle question va dans la section qui convient, avec le numéro suivant, le
  constat et une proposition. Avec le module « reprise d'un logiciel existant » :
  les constats sur l'original viennent de la lecture de sa copie dans `legacy/`,
  sans l'avoir lancé ; leur détail technique est dans l'inventaire du logiciel
  repris (`CLAUDE.md`, « Reprise d'un logiciel existant »). Si la version en
  service chez son utilisateur a été modifiée depuis, le responsable métier le
  signale.
- **Le relecteur des PR fait un premier filtre métier** (`docs/guide-git.md`,
  « Faire relire ») : un doute qu'il ne peut pas trancher devient une nouvelle
  question, avec « (signalé par <prénom> le JJ/MM/AAAA) » dans la colonne « Sujet ».

## Ce que le code applique en attendant une réponse

**Pour le responsable métier.** Pour avancer, le projet applique déjà certaines
propositions de ce document. Répondre autrement reste possible : la colonne « Si la
réponse diffère » dit ce que cela coûterait. Tant que les données sont fictives,
changer d'avis ne coûte que du code ; ensuite, il faut aussi reprendre les données
déjà saisies.

**Pour l'équipe.** Une ligne par point marqué `# EN ATTENTE` dans le code. La
recherche de `EN ATTENTE` dans le code et ce tableau citent les mêmes numéros.

| N° | Ce que le code fait en attendant | Où | Si la réponse diffère | Depuis | Tranché le |
| --- | --- | --- | --- | --- | --- |
| <à adapter : A1> | | | | | |

## Les points

Une section par thème, une lettre par section (<à adapter : par exemple A pour les
règles de calcul, B pour les documents remis aux clients>). Un numéro ne change
jamais de section.

| N° | Sujet | Constat | Proposition | Peut attendre ? | Réponse |
| --- | --- | --- | --- | --- | --- |
| A1 | <à adapter> | ce qu'on a constaté, et où | ce que l'équipe propose, et pourquoi | oui, jusqu'à l'étape N / non | |
