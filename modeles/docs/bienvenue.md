# Bienvenue sur <à adapter : nom du projet>

Une page pour rattraper le fil en cinq minutes : où en est le projet, ce que tu as
peut-être manqué, ce qui t'attend. Le détail est dans les PR (liens `#N`, sur GitHub)
et dans les documents cités ; inutile de tout lire d'un coup.

Dernière mise à jour : JJ/MM/AAAA. Elle décrit l'état du projet une fois fusionnées
les PR qu'elle cite.

<!--
Mode d'emploi de la mise à jour (invisible à l'affichage ; docs/outils.md,
« Nouveautés de bienvenue.md au démarrage ») :
- Qui : chaque PR, quel que soit son auteur, pour que chaque membre sache ce
  qu'ont fait les autres.
- Quand : à l'ouverture de la PR (ou à son passage en « prête à relire »), avec
  son vrai numéro, sous l'accord de l'envoi (skill preparer-la-pr, section 6),
  dans un commit à part. Le texte est préparé avant et présenté avec la
  description.
- Quoi, dans ce commit :
  1. le lien vers la PR sur la ligne de son étape, ou de l'outillage, dans « Où
     en est le projet » (le contrôle au commit l'exige pour chaque PR des
     nouveautés) ;
  2. une ligne en haut de « Depuis la dernière étape close », 40 mots environ,
     jamais de récit : date, lien, ce que les autres membres peuvent désormais
     faire, savoir ou doivent respecter (dont ce qu'il faut faire après avoir
     récupéré le code), et le document du détail ;
  3. retirer les lignes que l'auteur de la PR a déjà lues : `welcome.py
     removable` les donne (lignes dont toutes les PR sont d'autres membres et
     lues par lui ; lectures notées seulement avec la lecture au démarrage,
     ci-dessous, sinon l'auteur les repère lui-même) ; une consigne encore à
     faire passe dans « Ce qui t'attend ». Limite : pensé pour deux membres ; à trois ou plus, une ligne
     peut être retirée avant qu'un troisième membre l'ait lue (`docs/outils.md`,
     « Nouveautés de bienvenue.md au démarrage », « Limites connues ») ;
  4. si le fichier dépasse 1 000 mots affichés (hors ce mode d'emploi et les
     adresses des liens ; `welcome.py count`) : les 5 lignes les plus récentes
     restent entières, les plus anciennes se regroupent par sujet et par auteur,
     une ligne de liens chacune, pour qu'une seule personne ait à confirmer leur
     lecture. Une ligne regroupée ne mélange jamais les PR de deux auteurs.
  Ajuster au besoin « Ce qui t'attend », et la date « Dernière mise à jour ».
- Contrôle au commit (pre-commit, `welcome.py check`) : refuse plus de 1 000 mots,
  ou une PR des nouveautés absente de « Où en est le projet ».
- Lecture (modules « garde-fous de Claude Code » et « PR empilées ») : au
  démarrage (première session du jour, ou nouvelle PR), le hook stack_guard.py
  donne à Claude les nouveautés pas encore lues par le membre ; Claude les résume
  et lui demande de confirmer leur lecture.
- Quand une étape se clôt : la PR de clôture résume la ligne de l'étape dans « Où
  en est le projet » (dates, liens, liste de contrôle) et vide « Depuis la
  dernière étape close » ; une consigne encore à faire passe dans « Ce qui
  t'attend ».
-->

## Le projet en trois phrases

<à adapter : ce que fait le logiciel, pour qui, et la ligne rouge produit. Le code
est écrit en grande partie avec Claude Code, encadré par des règles que Claude lit
lui-même (`CLAUDE.md`).>

## Où en est le projet

Le statut détaillé des étapes est dans la feuille de route
(`docs/plan-et-decisions.md`, section 3). Une ligne par étape, avec les liens vers
ses PR :

- **Mise en place** (à faire) : structure du dépôt, règles, plan.
- <à adapter : une ligne par étape, au format « **Étape N, sujet** (statut) : ce
  qu'elle contient en une phrase — [#N](adresse de la PR), [#N](adresse) ».>

## Depuis la dernière étape close

La plus récente en haut. Pour tout ce qui précède : « Où en est le projet ».

Rien pour l'instant. Format d'une ligne :
« JJ/MM — [#N](adresse de la PR) : ce qui change pour toi, en une phrase (document
où trouver le détail). »

## Ce qui t'attend

- **L'étape en cours de la feuille de route** (`docs/plan-et-decisions.md`) : lire
  d'abord sa liste de contrôle (`docs/listes-de-controle.md`).
- **Après avoir récupéré le code** : comparer ton `.env` à `.env.example`, lancer
  les migrations et relire le `README`.
- **Les PR qui attendent ta relecture** : demande à Claude « fais-moi le point », il
  les vérifie sur GitHub. Attendre que la CI soit verte avant de relire. Pour
  fusionner une PR : choisir **« Squash and merge »** (pas l'option par défaut).

## Par où commencer

1. `docs/plan-et-decisions.md` : le projet, la feuille de route ; l'index des documents est
   dans `docs/index-des-documents.md`.
2. `docs/guide-git.md` : comment on travaille, de la branche à la fusion.
3. `docs/guide-prompting.md` : comment rédiger une demande à Claude Code.

## Besoin d'aide

Demander à Claude Code : « Je me replonge dans le projet, fais-moi le point ». Il
commencera par te demander qui tu es, puis adaptera ses explications.
