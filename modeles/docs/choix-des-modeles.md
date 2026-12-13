# Choisir le modèle et l'effort d'une session

Module « choix du modèle et de l'effort », à l'essai (`docs/questions-ouvertes.md`).
Né hors du projet d'origine, dans un autre projet, d'un essai comparé de Fable 5.2
et d'Opus 5.5 sur un même chantier, le 28/11/2026 (section 7), et de la
documentation d'Anthropic (skill `claude-api`, tableau des modèles du 03/11/2026).
La règle de la revue de sécurité (section 3.3) est née autrement : d'un échange du
03/12/2026 entre un membre et une conversation sur Fable 5.2, sans essai.

Ce document dit **quel modèle et quel effort** donner à chaque session et à chaque
agent du dépôt, **quelles phrases** mettre dans leurs consignes, et **comment
vérifier** ce choix par un second essai. Il complète `docs/guide-prompting.md`
(« Niveaux d'effort », « Sous-agents ») et, avec le module « orchestration de
sous-sessions », `docs/orchestrer-des-sessions.md`.

C'est une règle provisoire : elle repose sur un seul essai, et sa section 3.3 sur
aucun. La revoir après le second essai (section 8), ou à la sortie d'un nouveau
modèle.

Dernière mise à jour : JJ/MM/AAAA.

## 1. En bref

- **Opus 5.5** orchestre, implémente les chantiers courants et rédige les textes
  qui doivent rester fidèles à une source.
- **Fable 5.2** sert à concevoir : spécification, architecture d'un chantier,
  consigne délicate, chantier ouvert où la conception compte plus que la prudence.
  Toujours en effort **Élevé**, pas Extra.
- **Sonnet 5.5** relit le code et fait les lectures qui demandent du jugement ;
  **Haiku 5.5** fait les lectures simples et les relevés mécaniques. Jamais Fable
  pour ces tâches.
- **La revue de sécurité** fait exception : plus le code est exposé, plus le
  modèle est capable, et elle ne lit que les fichiers sensibles (section 3.3).
- **Avant toute fusion**, chaque branche est vérifiée par un autre modèle que celui
  qui l'a écrite, puis par l'orchestration dans l'application réelle.

## 2. Vocabulaire

**Les modèles**, du plus cher au moins cher, au 03/11/2026 (skill `claude-api`,
tableau des modèles et guide de migration). Prix et capacités vieillissent : les
revoir à chaque nouveau modèle, sur la page des prix d'Anthropic.

| Modèle | Identifiant | Prix de l'API (entrée / sortie, par million de jetons) | Lecture du cache, par million | Effort par défaut dans l'API |
|---|---|---|---|---|
| Fable 5.2 | `claude-fable-5-2` | 8 $ / 40 $ | 0,20 $ | Élevé |
| Opus 5.5 | `claude-opus-5-5` | 4 $ / 20 $ | 0,20 $ | Moyen |
| Sonnet 5.5 | `claude-sonnet-5-5` | 2 $ / 10 $ | 0,10 $ | Élevé |
| Haiku 5.5 | `claude-haiku-5-5` | 0,10 $ / 0,50 $ jusqu'à 100 000 jetons d'entrée ; 0,50 $ / 2,50 $ au-delà | 0,01 $ ; 0,05 $ au-delà | Moyen |

Les quatre ont une fenêtre de contexte d'un million de jetons et écrivent au plus
128 000 jetons par réponse. Ces prix sont ceux de l'API : ils donnent l'ordre de
grandeur. Un forfait ne compte pas en dollars mais en pourcentage de quota, et sa
façon de peser chaque modèle n'est pas publiée. Avec le module « conversations et
jetons », `docs/consommation-ia/tarifs.csv` donne tous les tarifs datés. Pour
Haiku, la lecture du cache vaut un dixième du prix d'entrée (guide de migration
du skill).

**L'effort** règle combien le modèle réfléchit avant d'agir : Faible (`low`), Moyen
(`medium`), Élevé (`high`), Extra (`xhigh`), Max (`max`) ; grille d'usage dans
`docs/guide-prompting.md`, « Niveaux d'effort ». Plus l'effort est haut, plus le
travail est long et consomme de quota. D'après la documentation d'Anthropic :

- **Fable** : commencer en Élevé. L'essentiel du gain est acquis à ce niveau ;
  Extra consomme beaucoup plus pour un gain inégal, à réserver là où un gain a été
  mesuré. En Élevé et au-delà, Fable réfléchit avant presque chaque réponse, même
  une simple salutation.
- **Opus 5.5** : en Moyen, il dépasse déjà Opus 5 en Élevé sur le code et le
  travail d'analyse (tests d'Anthropic). Extra est à garder pour les chantiers
  longs.
- **Le modèle par défaut** reste Opus 5.5 pour la plupart des travaux. La
  documentation conseille de passer à Fable sur demande expresse, ou quand Opus,
  même à un effort plus haut, ne suffit pas. Ce document fait de la conception
  l'un de ces cas, d'après l'essai (section 3).

**Les quotas du forfait** : une fenêtre de 5 heures, une limite hebdomadaire tous
modèles, et une limite hebdomadaire propre à Fable (constaté le 28/11/2026). On
les lit dans la carte d'usage de l'application de bureau, ou par l'outil d'usage
des sessions. Le module « pause avant la limite d'usage » (skill
`pause-avant-limite`) dit quand s'arrêter avant une limite.

## 3. Quel modèle pour quel rôle

| Rôle | Modèle | Effort | Pourquoi |
|---|---|---|---|
| **Orchestration** : consignes, vérification, synthèse, décisions de fusion | Opus 5.5 | Élevé au quotidien ; Extra pour écrire la consigne d'un gros chantier ou comparer des branches | Une fusion demande de vérifier et de protéger l'existant : c'est le point fort d'Opus dans l'essai. L'orchestration est aussi la session la plus longue de la journée (environ 320 000 jetons de contexte après une journée, dans l'essai), donc la plus coûteuse : un jeton écrit par Opus coûte moitié moins que par Fable, et ses tours sont plus courts dans un échange suivi avec le membre. |
| **Conception** : spécification, architecture d'un chantier, consigne délicate | Fable 5.2 | Élevé | Dans l'essai, Fable a mieux suivi l'esprit de la consigne et conçu des outils plus faciles à faire évoluer. Une spécification est un travail court, donc peu coûteux en quota. Une session Fable courte écrit la spécification dans le dossier de notes ; l'orchestration la relit avec le membre et la fait valider point par point avant tout code. |
| **Implémentation d'un chantier** | Opus 5.5 par défaut. Fable 5.2 si le chantier est surtout de la conception (nouvel outil, nouvelle architecture) et qu'il reste du quota Fable. | Opus : Élevé ; Extra pour un chantier long sur beaucoup de fichiers. Fable : Élevé. | Opus est plus rapide et plus prudent sur l'existant : à préférer quand des données ou des comportements existants ne doivent jamais bouger. Avec Fable, mettre dans la consigne les phrases de la section 4.1. |
| **Relecture ou vérification croisée** | Toujours un autre modèle que celui qui a écrit le code. D'abord une relecture du code par Sonnet 5.5, puis des contrôles ciblés de l'orchestration Opus dans l'application réelle et le navigateur. Une relecture par Fable seulement pour un chantier critique écrit par Opus. | Sonnet : Élevé, pas Extra. | Les défauts ne se voient que d'un regard extérieur (section 5). Une relecture lit beaucoup et écrit peu, et Sonnet coûte la moitié d'Opus. Les contrôles dans l'application demandent la rigueur d'Opus. |
| **Revue de sécurité** (`/security-review`, relecture d'un domaine dans une revue de tout le code) | Selon ce que le code protège : tableau de la section 3.3. Jamais le modèle qui a écrit le code. | Élevé, à la place de l'Extra de la règle de base (`docs/guide-prompting.md`, « Niveaux d'effort ») | Une revue de sécurité cherche ce que fait le code sur une entrée hostile : c'est la fidélité au comportement réel, que Sonnet juge moins bien d'après l'essai (section 5, appréciation sans mesure). D'où Fable pour le code exposé ; le reste du code relève d'un risque plus faible, et Sonnet y suffit. Déduit, sans mesure (section 3.3). |
| **Tâches mécaniques et lectures** : recherche, inventaire, résumé de fichiers, relevés | Haiku 5.5 pour les lectures simples dont le résultat se vérifie (agent `lecteur`). Sonnet 5.5 quand il faut juger (par exemple, trier les avertissements d'un outil de contrôle), dans une session ouverte sur ce modèle (section 3.1). | Haiku : Faible, fixé par l'agent `lecteur`. Sonnet : Moyen ou Élevé. | Haiku coûte 40 fois moins qu'Opus par jeton d'entrée ou de sortie jusqu'à 100 000 jetons d'entrée, 8 fois moins au-delà ; en lecture du cache, 20 fois moins (4 fois au-delà). La documentation le destine aux travaux en volume et aux tâches de sous-agent ; en Faible, dans une longue consigne d'agent, il saute plus volontiers une recherche ou une vérification, ou s'arrête avant la fin. D'où des lectures courtes dont le résultat se vérifie. |
| **Rédaction fidèle à une source** : textes repris ou résumés d'une source, correction de défauts d'extraction | Opus 5.5. Les sous-agents qui rédigent en volume restent sur le modèle de la session, relus par elle : aucun agent fourni ne fixe Sonnet (section 3.1). | Élevé | Le texte doit rester fidèle à sa source, et les ajouts se présenter comme tels. Opus 5.5 est documenté comme bien moins enclin que la génération précédente à avancer un chiffre ou une source que ses entrées ne portent pas, avec une prose claire. Le volume rendrait Fable trop coûteux, sans avantage attendu. |

### 3.1 Mise en pratique

- **Lancer une session Fable depuis l'orchestration.** Constaté le 28/11/2026 dans
  l'application de bureau : une session ne lance pas directement une session sur un
  modèle plus cher que le sien. Depuis une orchestration Opus : lancer la session
  sur Opus avec une consigne d'attente (« attends la consigne »), la passer sur
  Fable 5.2 en effort Élevé, puis lui envoyer la vraie consigne. Le membre peut
  aussi l'ouvrir lui-même. L'inverse, une session Fable qui lance une session Opus,
  se fait directement. Même plafond pour l'effort : une session ne lance pas une
  session à un effort plus haut que le sien (description de l'outil de lancement,
  lue le 29/11/2026 ; non essayé). Une orchestration en Élevé qui veut un chantier
  en Extra le fait régler par le membre, ou passe elle-même en Extra avant de
  lancer. Ne jamais envoyer la vraie consigne avant le bon réglage. Constaté le
  29/11/2026 : une session lancée avec sa consigne complète, sur un modèle et un
  effort plus bas que prévu, a tout exécuté une première fois avant d'être réglée ;
  le travail a été refait.
- **Les agents prennent le modèle de leur session.** Sans précision, un agent lancé
  par une session Fable tourne sur Fable. Un rôle confié à un modèle moins cher
  passe par un agent du projet qui fixe ce modèle : `lecteur` et `lecteur-web`
  fixent Haiku (`docs/guide-prompting.md`, « Sous-agents », qui écarte le paramètre
  `model` à l'appel). Aucun agent fourni ne fixe Sonnet : une relecture sur Sonnet
  se fait dans une session ouverte sur ce modèle. Un modèle par défaut des agents
  existe aussi (variable `CLAUDE_CODE_SUBAGENT_MODEL`, documentation de Claude
  Code, lue le 30/11/2026) ; il est écarté : il s'appliquerait à tous les agents
  qui ne fixent pas leur modèle, relectures et revues de sécurité comprises, que
  `docs/guide-prompting.md` garde sur le modèle de la session (pour la revue de
  sécurité : puce suivante).
- **Lancer une revue de sécurité.** Dans une session ouverte sur le modèle du
  tableau (section 3.3), en effort Élevé, réglée avant de recevoir la consigne.
  Pas dans un sous-agent de la session qui a écrit le code : un sous-agent prend
  le modèle de sa session, et le code serait relu par son auteur, contre la règle
  de la section 3. La règle de base du guide (« dans son sous-agent ») ne
  convient donc que si la session qui lance le sous-agent est déjà sur le modèle
  du tableau et n'a pas écrit le code. Pour Fable depuis une orchestration Opus :
  consigne d'attente, réglage, puis vraie consigne (première puce) ; quota Fable
  lu avant (dernière puce). La consigne porte les phrases de la section 4.4.
  Aucun agent fourni ne fixe le modèle de la revue, comme `lecteur` fixe Haiku :
  essai à faire (`docs/questions-ouvertes.md`).
- **L'effort d'un agent** ne se fixe que si le membre, `CLAUDE.md` ou un skill le
  demande expressément. C'est pourquoi `CLAUDE.md` renvoie à ce tableau (« Façon de
  travailler ») : sans cette ligne, Claude ne l'appliquerait pas de lui-même.
- **Régler l'effort au début de la session**, plutôt que faire des allers-retours :
  dans l'API, changer l'effort de toute une conversation fait relire le contexte
  hors cache, donc au prix plein (non vérifié dans l'application).
- **Lire le quota Fable avant de lancer une session Fable.** Dans l'essai, une
  session Fable en Extra, pour environ deux heures de travail, a pris 30 % de la
  limite hebdomadaire Fable. Compter au plus deux ou trois chantiers Fable par
  semaine tant que le second essai n'a pas mesuré le coût en Élevé.

### 3.2 Pourquoi pas l'orchestration sur Fable

La question s'est posée : une orchestration sur Fable qui délègue à des sessions
Opus. Elle a deux avantages : une session Fable lance directement des sessions
Opus, et la documentation rapporte de bons résultats de Fable comme planificateur
d'autres modèles. Elle n'est pas retenue, pour cinq raisons :

1. **Le quota.** L'orchestration est la session la plus longue de la journée. Si
   deux heures de chantier ont pris 30 % de la limite hebdomadaire Fable, une
   journée d'orchestration atteindrait sans doute la limite en un ou deux jours
   (estimation). Il ne resterait plus de Fable pour concevoir.
2. **Le coût des petits tours.** En effort Élevé et au-delà, Fable réfléchit avant
   presque chaque réponse. Les nombreux petits tours d'une orchestration
   (questions, points d'étape, vérifications) coûteraient cher : chaque jeton écrit
   coûte deux fois plus que sur Opus.
3. **La lenteur.** Les tours de Fable sont plus longs, ce qui gêne dans un échange
   suivi avec le membre. La documentation le décrit comme fait pour les longues
   tâches où l'on revient chercher le résultat.
4. **Des comportements coûteux ici.** D'après la documentation, Fable délègue
   volontiers quand les consignes y invitent (celles de ce dépôt le font :
   `docs/guide-prompting.md`, « Sous-agents ») ; en Extra, il lance des agents pour
   relire son propre travail ; et il applique à la lettre les précautions
   accumulées dans la mémoire, les notes et les consignes, au point de demander des
   accords inutiles quand plusieurs agents travaillent ensemble. Ce dépôt a
   beaucoup de règles « jamais ».
5. **Le profil.** L'orchestration doit vérifier, protéger l'existant et décider
   d'une fusion : c'est le profil qu'Opus a montré dans l'essai.

Autres combinaisons possibles, selon la situation :

| Combinaison | Quand |
|---|---|
| Fable pour concevoir, Opus pour exécuter et orchestrer | **Par défaut** (ce document) |
| Opus partout, relecture par un autre modèle (Sonnet ; Fable pour un chantier critique) | Petits et moyens chantiers, ou quota Fable bas |
| Opus partout, Sonnet et Haiku pour lire, sans Fable | Semaine où le quota manque |
| Double chantier : le même chantier confié à Opus et à Fable en parallèle, puis comparé | Seulement pour un chantier critique : chaque branche révèle les défauts de l'autre, mais cela coûte deux chantiers |
| Orchestration Fable, chantiers Opus | Non retenue ; à essayer seulement selon la section 8, étape 9 |

### 3.3 Revue de sécurité : plus le code est exposé, plus le modèle est capable

Règle à l'essai, née le 03/12/2026 d'un échange entre un membre et une
conversation sur Fable 5.2, pas d'un essai.

**Le principe**, posé par le membre, en deux moitiés à garder ensemble :

1. Une revue de sécurité vérifie ce que Claude a produit. Le modèle qui la fait
   suit ce que le code protège, jusqu'au plus capable pour un code d'un projet
   commercialisable, qu'une menace extérieure peut attaquer.
2. On ne dépense pas plus que ce niveau de risque ne demande : le modèle le plus
   économe en ressources capable de la tâche, pour limiter l'impact
   environnemental.

| Ce que le code protège | Revue de sécurité |
|---|---|
| Code exposé à l'extérieur : connexion, droits, données personnelles, montants | Fable 5.2, Élevé |
| Tout code lancé sur un poste ou en CI sur une entrée venue d'un dépôt : hooks, scripts des skills, outils de l'accueil, CI, réglages de Claude Code | Fable 5.2, Élevé, sur ces seuls fichiers |
| Le reste du code | Sonnet 5.5, Élevé |
| Documents, tests | aucune |

La première ligne vaut pour toutes les zones sensibles de la liste de `CLAUDE.md`
(« Sécurité et données personnelles », la liste qui impose `/security-review`) :
le tableau n'en cite que quatre, sans recopier la liste. La deuxième vaut pour
le code lancé sur un poste ou en CI sur une entrée venue d'un dépôt, réglages
de Claude Code compris, que la même rubrique range aussi en zone sensible ;
elle seule en donne la liste. Le reste du code n'impose pas de revue : sa ligne vaut
quand une revue le couvre quand même (revue de tout le code, `docs/securite.md`).

Le modèle qui a écrit le code est exclu de sa revue (section 3). Quand Fable a
écrit le code, ou n'a plus de quota (section 3.1, dernière puce) : Opus 5.5 en
Élevé, s'il n'a pas écrit le code ; sinon la revue attend, et le membre décide.
Deux autres cas n'ont pas de modèle : le garde-fou de cybersécurité refuse la
revue (section 4.4), ou Sonnet a écrit le reste du code qu'une revue couvre. Là
aussi, la revue attend, et le membre décide. Déduit, sans mesure.

**Deux leviers compensent en grande partie le choix du modèle** (déduit des prix
de la section 2 et de la part des zones sensibles constatée en section 6) :

- le périmètre : la revue lit les fichiers des zones sensibles, nommés dans la
  consigne, pas toute la PR ;
- une seule passe, en dernier : l'ordre des revues du skill `preparer-la-pr`
  (section 2) l'assure déjà.

Le calcul : dans la pile de la section 6, le code des zones sensibles fait
environ un tiers des lignes. Ne lire que ce tiers divise la lecture par trois
environ ; passer de Sonnet à Fable multiplie le prix par quatre en entrée et en
sortie, par deux en lecture du cache. Le périmètre compense donc le modèle, sans
le dépasser. C'est une estimation sur les prix de l'API, pas une mesure.

**Ce qui est établi, et d'où.**

- Règle déjà posée par ce document : une branche est relue par un autre modèle
  que celui qui l'a écrite (section 3).
- Pour Fable, commencer en Élevé : au-delà, les gains sont inégaux et l'Extra
  consomme beaucoup plus (section 2, documentation d'Anthropic).
- Fable 5.2, Opus 5.5 et Sonnet 5.5 ont un garde-fou de cybersécurité qui peut
  refuser une demande (`stop_reason: "refusal"`, catégorie `cyber`). Chercher des
  failles dans du code source est permis ; ce qui aide à écrire un exploit ne
  l'est pas (skill `claude-api`, guide de migration).
- Fable coûte quatre fois Sonnet par jeton en entrée et en sortie, deux fois en
  lecture du cache (section 2).
- Coûts constatés sur un poste, le 02/12/2026 : section 6.

**Ce qui n'est qu'un raisonnement.**

- Aucune mesure ne compare les modèles sur la recherche de failles, ni dans le
  kit, ni dans la documentation lue : la règle est déduite des faits ci-dessus.
- Elle a été proposée par une conversation sur Fable 5.2 : le modèle se juge
  lui-même.
- Aucune donnée sur l'énergie par modèle : le prix de l'API est le seul indice,
  imparfait.
- Le coût de Sonnet en Extra sur une revue de sécurité n'est pas mesuré. Que
  Fable en Élevé sur le seul tiers sensible d'une pile coûte du même ordre que
  Sonnet en Extra sur toute la pile est une estimation.
- Le risque réel d'un refus du garde-fou sur une revue de sécurité n'est pas
  mesuré.
- Qu'un relecteur sur Sonnet juge bien la structure, les tests et la
  documentation, moins bien la fidélité au comportement réel, est une
  appréciation tirée de l'essai du 28/11/2026 (sections 5 et 7), pas une mesure.
  La règle s'appuie dessus : une revue de sécurité cherche ce que fait le code
  sur une entrée hostile. Le seul fait relevé par cet essai sur la fidélité au
  comportement joue contre elle : le contrôle nouveau écrit par Fable manquait
  9 cas, que celui d'Opus voyait (section 7). C'était un travail d'écriture, pas
  une relecture.
- L'Élevé pour Sonnet sur le reste du code, à la place de l'Extra de la règle de
  base, est rapproché de la section 5 (« l'Élevé suffit pour une première
  lecture ») : ce constat vient d'une relecture, pas d'une revue de sécurité.
- La limite du périmètre par la consigne n'a pas été essayée avec
  `/security-review` (section 4.4) : le levier du périmètre repose dessus.

Le second essai compare, sur une même revue, Sonnet 5.5 en Extra et Fable 5.2 en
Élevé (section 8, étape 10). Il ne met pas à l'épreuve Sonnet en Élevé sur le
reste du code.

## 4. Phrases de consigne

À coller dans la consigne d'une session lancée ou d'un sous-agent, selon son
modèle. Chaque phrase corrige un défaut observé dans l'essai ou documenté par
Anthropic.

### 4.1 Pour une session Fable

- « Tout changement d'un comportement existant passe derrière une version des
  règles ou une option, et le comportement d'origine reste le défaut pour les
  données existantes. » (Dans l'essai, Fable a changé une règle de structure
  existante sans la protéger, alors qu'il avait créé une version des règles pour
  d'autres changements.)
- « Essaie chaque outil nouveau ou modifié sur une entrée mal formée ou vide, et
  fais-le échouer avec un message clair. » (L'outil de comparaison de Fable
  plantait sur une entrée mal formée, malgré 59 tests ajoutés.)
- « Ajoute des tests à la taille des fichiers de tests voisins : un test ciblé par
  comportement demandé. Les essais jetables ne restent pas dans le dépôt. » (Fable
  écrit volontiers plus de tests et de code que demandé.)
- « Lance tes lectures avec l'agent `lecteur` (Haiku), pas sur Fable. »
- « Sont approuvés sans redemander : … », avec la liste exacte des actions
  approuvées. (La documentation note que Fable applique les règles d'accord à la
  lettre : une règle vague le fait attendre un accord inutile.)
- Ne pas écrire que la session est seule maître de la conception du code quand
  l'existant doit rester tel quel : d'après la documentation, Fable restructure
  alors davantage et, hors correction de bogue, change le comportement d'une
  fonctionnalité existante dans un essai sur six à dix, plus souvent à un effort
  plus haut. En Élevé aussi, protéger l'existant par la première phrase de cette
  section et relire le diff, pas seulement le compte rendu (section 4.3).

### 4.2 Pour une session Opus

- « Avant de reprendre une fonction existante, vérifie qu'elle fait ce que demande
  la consigne sur des exemples réels ; signale et corrige ses défauts. » (Dans
  l'essai, Opus a repris telle quelle une fonction existante de mise en forme des
  titres, qui écrivait « Titre ii » et « Deuxieme partie ». La réponse du membre à
  cette session était aussi moins précise : le défaut ne tient pas qu'au modèle.)
- « Un document de règles reste générique : aucun nom propre du projet ni du
  métier. » (Le document de règles d'Opus nommait le produit concerné, contre la
  consigne.)

### 4.3 Pour toute session de chantier

- « Aucune donnée existante ne change : compare les sorties normalisées et la
  version construite avant et après, et donne le résultat. » (Les deux sessions
  l'ont fait ; c'est ce qui a permis de vérifier vite.)
- « Dans ton compte rendu, liste tout changement de comportement existant, même
  petit, avec le fichier et la fonction. » (La documentation note que le résumé
  final de Fable omet souvent les petits changements.)
- « Les décisions du membre sont… » : répondre d'avance, dans la consigne, aux
  questions prévisibles. Les réponses données en cours de route diffèrent d'une
  session à l'autre et rendent les résultats difficiles à comparer.

### 4.4 Pour une relecture

- Relecture à l'aveugle : ne pas dire au relecteur quel modèle a écrit la branche.
- Lui donner une grille fixée avant (les critères de la section 8) et lui demander
  de **relire le diff, pas le compte rendu**.
- Lui demander de vérifier au moins un comportement dans l'application réelle
  (outil de contrôle du projet, écran concerné), pas seulement le code.

Pour une revue de sécurité, en plus :

- « Limite la revue à ces fichiers : … », avec la liste nommée des fichiers
  sensibles de la PR (section 3.3). Le reste de la PR n'est pas à lire.
- « Pour chaque faille, donne la preuve du défaut : l'entrée, l'état, le résultat
  obtenu. N'écris jamais d'exploit. »
- « Si le garde-fou de cybersécurité refuse une demande, signale-le et
  arrête-toi : ne reformule pas pour le contourner. » (Chercher des failles dans
  du code source est permis, écrire un exploit ne l'est pas ; après un refus, la
  revue attend et le membre décide : section 3.3. La
  limite du périmètre par la consigne n'a pas été essayée avec
  `/security-review`.)

## 5. Vérifier avant de fusionner

L'essai l'a montré : **le compte rendu d'une session est exact mais incomplet**. Les
deux sessions annonçaient des résultats justes ; aucune ne signalait ses propres
défauts. Seule la vérification croisée les a trouvés. D'où deux étages, en plus de
la préparation et de la relecture de la PR (skills `preparer-la-pr` et
`relire-une-pr`) :

1. **Relecture du code par un autre modèle** (section 4.4), Sonnet 5.5 en Élevé.
   Une relecture en Extra a coûté 260 000 jetons en 28 minutes : l'Élevé suffit
   pour une première lecture.
2. **Contrôles ciblés de l'orchestration dans l'application réelle** : outil de
   contrôle du projet, comparaison des sorties, essai dans le navigateur. Dans
   l'essai, 9 cas qu'un contrôle nouveau de Fable laissait passer n'ont été
   confirmés que dans le navigateur. Une relecture du code seule ne l'aurait pas
   montré : un relecteur sur Sonnet juge bien la structure, les tests et la
   documentation, moins bien la fidélité au comportement réel.

L'orchestration surveille aussi ce que font les autres sessions : pendant l'essai,
elle a remarqué qu'un commit avait été fait directement sur `main` par une autre
session et envoyé sur GitHub. Avec le module « garde-fous de Claude Code », le hook
`push_guard.py` refuse ces envois à Claude.

## 6. Ce que coûte chaque modèle

- **Mesuré** (essai du 28/11/2026) : une session Fable en Extra, pour un chantier
  d'environ deux heures en deux commits, a pris environ 30 % de la limite
  hebdomadaire Fable. Relevé le 29/11/2026 vers 0 h 30 : 66 % de la fenêtre de
  5 heures, 38 % de la limite hebdomadaire tous modèles, 30 % de la limite
  hebdomadaire Fable. Ces 30 % comprennent peut-être des agents lancés en interne
  par la session Fable, qui prennent son modèle sans réglage : non vérifié. La
  part d'Opus n'a pas pu être isolée : d'autres sessions tournaient sur le compte.
- **Prix de l'API** : Fable coûte deux fois Opus par jeton écrit ou lu hors cache ;
  la relecture du contexte en cache coûte le même prix. Sonnet coûte la moitié
  d'Opus. Haiku coûte quarante fois moins jusqu'à 100 000 jetons d'entrée et huit
  fois moins au-delà ; en lecture du cache, vingt fois moins, et quatre fois
  au-delà. Fable coûte quatre fois Sonnet par jeton écrit ou lu hors cache, deux
  fois en lecture du cache.
- **Constaté sur un poste**, le 02/12/2026, au tarif de l'API, sur une pile
  d'environ 6 800 lignes ajoutées, dont le code des zones sensibles fait environ
  un tiers : deux relectures de toute la pile par Sonnet en Élevé, 3,96 $ et
  3,17 $, 18 défauts trouvés en tout ; une session Fable en Élevé, en lecture
  seule, 43 tours, 8,94 $. Aucune n'était une revue de sécurité limitée aux
  fichiers sensibles : la session Fable écrivait une spécification, en lecture
  seule ; les deux relectures par Sonnet étaient des relectures générales, et
  leurs 18 défauts n'étaient pas tous de sécurité. Ces montants donnent un ordre
  de grandeur, pas le coût de la règle de la section 3.3.
- **Pas encore connu** : si l'usage de Fable compte aussi dans la limite
  hebdomadaire tous modèles ; comment le forfait pèse chaque modèle ; ce que coûte
  Fable en Élevé plutôt qu'en Extra ; ce que coûte une revue de sécurité selon le
  modèle et l'effort (section 3.3). Le second essai (section 8) mesure le
  premier, le troisième et le quatrième point, et donne une idée du deuxième.

## 7. L'essai du 28/11/2026, en résumé

**Le dispositif.** Deux sessions ont reçu la même consigne, à partir du même
commit : réunir en un seul endroit des règles et des outils jusque-là répartis
entre deux parties du dépôt. L'une sur Opus 5.5, l'autre sur Fable 5.2, toutes deux
en effort Extra pour le premier commit. L'orchestration, sur Opus 5.5, a ensuite
comparé les deux branches sur huit critères (section 8, étape 5), avec une
relecture du code à l'aveugle par Sonnet 5.5.

**Les résultats.**

- **Points communs.** Aucune règle du dépôt enfreinte, aucune donnée existante
  modifiée, tests verts après une fusion d'essai avec `main`. Les deux ont posé les
  mêmes questions au membre et lancé une session en lecture seule, sur Sonnet 5.5,
  pour détailler les avertissements de l'outil de contrôle.
- **Vitesse.** Opus a livré son premier commit 20 minutes avant Fable (1 h 10
  contre 1 h 30). Son inventaire des fichiers d'entrée est trois fois plus rapide.
  L'écart au second commit (18 minutes) dépend de l'heure des réponses du membre.
- **Volume.** Fable a touché 37 fichiers et ajouté 59 tests ; Opus 31 fichiers et
  36 tests.
- **Fable en avance** : fidélité à l'esprit de la consigne (document générique,
  invite du modèle construite à partir des règles, inventaire qui réutilise les
  convertisseurs existants), conception plus facile à faire évoluer (version des
  règles, option nouvelle plutôt que changement imposé), mise en forme des titres
  soignée, préférence du relecteur à l'aveugle.
- **Opus en avance** : contrôle nouveau fidèle au comportement du programme
  existant (Fable manquait 9 cas), outil de comparaison robuste, prudence sur
  l'existant (il a gardé l'ancienne règle de structure pour ne pas changer des
  données déjà importées), vitesse.
- **Défauts propres à Fable** : changement d'une règle existante non protégé,
  plantage sur une entrée mal formée, contrôle nouveau trop large, inventaire lent.
- **Défauts propres à Opus** : titres mis en forme avec des erreurs (« Titre ii »,
  « Deuxieme partie »), document de règles qui nomme le produit, règle de nommage
  « tout ou rien ».
- **Coût.** 30 % de la limite hebdomadaire Fable pour la session Fable.

**Les limites.**

- Un seul essai, sur une seule tâche.
- Le membre n'a pas fait les mêmes réponses aux deux sessions. Sur la mise en forme
  des titres, Opus a reçu « oui », Fable « oui » avec l'indication d'améliorer la
  fonction existante ; sur la règle de nommage, deux consignes différentes. Ces deux
  critères ne départagent donc pas les modèles.
- L'effort de la session Opus au second commit n'est pas connu : elle était en
  Extra au premier commit et a été passée en Faible ensuite, à un moment inconnu.
  Un essai fixe l'effort de chaque session et le relève.
- L'orchestration qui a comparé tournait sur Opus. La relecture à l'aveugle
  (Sonnet) a préféré Fable : les deux regards ne vont pas dans le même sens.
  Cette préférence reste un indice faible : Sonnet juge mieux ce qui se voit
  (structure, tests, documentation) que la fidélité au comportement réel.
- Les comportements cités d'après la documentation d'Anthropic viennent de ses
  propres tests, pas du dépôt de l'essai.

## 8. Second essai : protocole

**But.** Répondre à trois questions qui changent les décisions de ce document :

1. Fable en Élevé garde-t-il son avantage de conception, pour beaucoup moins de
   quota qu'en Extra ?
2. Cet avantage tient-il quand le membre fait les mêmes réponses aux deux sessions ?
3. Pour une revue de sécurité, Fable en Élevé trouve-t-il ce que Sonnet en Extra
   ne trouve pas, et à quel coût ?

L'orchestration sur Fable ne s'essaie qu'ensuite, si la réponse à la première
question est favorable (étape 9).

**Étapes.**

1. **Chantier.** Un chantier réel de 30 à 45 minutes, avec une part de conception
   et un existant à protéger. Exemple tiré de l'essai : faire calculer une même
   grandeur de la même façon à deux endroits du code qui la calculent aujourd'hui
   différemment, sans changer aucune donnée existante.
2. **Mêmes conditions.** Une consigne unique, le même commit de départ, et les
   décisions répondues d'avance dans la consigne : aucune question au membre en
   cours de route. Si une question survient malgré tout, la même réponse écrite aux
   deux sessions.
3. **Deux sessions seulement** : Opus 5.5 en Élevé et Fable 5.2 en Élevé, avec les
   phrases de la section 4, effort relevé au début et à la fin. Les lectures de la
   session Fable passent par l'agent `lecteur` (Haiku), pas par Fable.
4. **Mesure du quota.** Lancer d'abord la session Opus seule, sans autre session
   active, et relever la fenêtre de 5 heures et la limite tous modèles avant et
   après. Lancer ensuite la session Fable, et relever la limite Fable et la limite
   tous modèles. On saura du même coup si Fable compte dans la limite tous modèles.
5. **Grille fixée avant de commencer** : les huit critères de la comparaison du
   premier essai.
   1. **Respect de la consigne** : grille point par point, fait / partiel /
      absent, avec la preuve dans le diff.
   2. **Rien de cassé** : tests passés deux fois, outil de contrôle du projet,
      sorties normalisées des données existantes identiques au départ, même
      version construite.
   3. **Justesse des contrôles nouveaux** : avertissements comparés cas par cas,
      et les écarts vérifiés dans l'application réelle, dans le navigateur.
   4. **Les outils sur de vraies entrées** : mêmes fichiers réels traités par les
      deux branches, contrôle de fidélité mot pour mot, outil de comparaison essayé
      sur un cas fabriqué et sur un cas réel.
   5. **Cas types** : petites entrées fabriquées qui couvrent les cas limites,
      traitées en simulation.
   6. **Code et documentation** : relecture à l'aveugle par un autre modèle, puis
      contrôles automatiques (caractères invisibles, renvois morts, noms propres
      du métier dans un code ou un document qui doit rester générique).
   7. **Coût de la fusion** : fusion d'essai avec le `main` du moment, sans rien
      écrire. On compte les conflits, puis on lance les tests et l'outil de
      contrôle sur le résultat.
   8. **Déroulement** : temps jusqu'au commit, questions posées, sessions et
      agents lancés, respect des consignes de déroulement, consommation du quota.

   S'y ajoutent deux contrôles nés du premier essai : chaque outil nouveau ou
   modifié est essayé sur une entrée mal formée (critère 4) ; tout changement d'un
   comportement existant est protégé par une version des règles ou une option
   (critère 2). Les critères 3 à 5 sont à adapter au chantier choisi.
6. **Relecture.** Relecture à l'aveugle par Sonnet 5.5 en Élevé, avec la même
   grille (section 4.4). Puis contrôles ciblés de l'orchestration dans
   l'application réelle.
7. **Règle de décision, écrite avant.** Si Fable en Élevé gagne sur la conception
   sans perdre sur les contrôles mécaniques, pour au plus
   <à adapter : plafond, en part de la limite hebdomadaire Fable ; 10 à 15 % dans le projet du premier essai, où celui-ci en avait pris 30 %>
   : ce document est confirmé, et Fable est admis pour les chantiers de
   conception. Sinon : Opus partout, et Fable gardé pour les spécifications.
8. **Plafond.** Arrêter la session Fable si elle dépasse
   <à adapter : plafond d'arrêt, en part de la limite hebdomadaire Fable ; 15 % dans le projet du premier essai>.
9. **Seulement si l'étape 7 est favorable**, essayer l'orchestration sur Fable : un
   cycle court (consigne, une session Opus, vérification, fusion proposée), Fable
   en Élevé, plafonné à
   <à adapter : plafond, en part de la limite hebdomadaire Fable ; 10 % dans le projet du premier essai>.
   Compter le quota, les demandes d'accord inutiles, les agents lancés et les
   défauts trouvés à la vérification.
10. **Revue de sécurité** (section 3.3). Sur une même branche écrite par Opus et
    les mêmes fichiers sensibles, nommés : une revue par Sonnet 5.5 en Extra et
    une par Fable 5.2 en Élevé, chacune dans sa session, avec les phrases de la
    section 4.4. Relever pour chacune : les failles trouvées, chacune avec sa
    preuve du défaut puis reproduite par un test ; les constats faux ; les refus
    du garde-fou ; le quota et le coût au tarif de l'API ; la durée. La règle de
    décision s'écrit avant de lancer.

**Coût estimé** : les plafonds des étapes 7 et 9 sur la limite Fable, et quelques
points de la limite tous modèles. Le coût de l'étape 10 n'est pas estimé : aucune
mesure ne le donne (section 3.3). Deux essais restent peu : traiter le résultat
comme une règle provisoire, et mettre ce document à jour.

## Sources

- L'essai du 28/11/2026, mené dans un autre projet que le projet d'origine du kit :
  comptes rendus des deux sessions, comparaison de l'orchestration, relecture à
  l'aveugle, usage du forfait relevé dans l'application.
- Skill `claude-api` de Claude Code (version groupée 2.1.330) : tableau des modèles
  du 03/11/2026, et guide de migration, sections sur Fable 5.2 et Opus 5.5 (choix de
  l'effort, comportements, délégation, précautions accumulées, rapports finaux,
  garde-fous et refus).
- L'échange du 03/12/2026 entre un membre et une conversation sur Fable 5.2, sur
  le modèle d'une revue de sécurité (section 3.3), et les coûts constatés sur un
  poste le 02/12/2026 (section 6).
