# Guide : rédiger une demande à Claude Code

Comment confier une tâche à Claude Code, et comment Claude Code confie lui-même une
tâche à un autre agent ou la note pour plus tard. Une seule méthode pour tous.

Dernière mise à jour : JJ/MM/AAAA.

## La méthode : trois parties

1. **La tâche** : ce qu'il faut faire.
2. **Le contexte** : les fichiers, documents et décisions utiles.
3. **Les scénarios de vérification** : ce qui doit être vrai pour que la tâche soit
   terminée. Ils disent à l'avance comment on saura que c'est fini et juste.

Exemple :

> **La tâche** : ajouter la date de naissance à la fiche client.
>
> **Le contexte** : le modèle client est dans `backend/clients/` ; les décisions sur
> la fiche sont dans `docs/decisions-produit.md`.
>
> **Les scénarios de vérification** : une date dans le futur est refusée ; un
> utilisateur ne voit pas la date de naissance d'un client qui ne lui est pas confié ; la date
> s'affiche au format français.

La longueur suit la taille de la tâche : un ou deux scénarios suffisent pour une
petite correction. Les scénarios se retrouvent ensuite dans la PR (rubrique
« Scénarios de vérification »).

## Ce que fait Claude Code à la réception d'une demande

En tête de son plan, il reformule la demande en trois parties : ce qu'il a compris,
le contexte qu'il va utiliser, les scénarios de vérification (ceux de la demande et
ceux qu'il propose). Un malentendu se voit ainsi avant qu'une ligne de code soit
écrite. Rien n'est modifié avant la validation du plan.

## Quand Claude Code confie lui-même une tâche

À un autre agent, à une autre session, ou pour plus tard (tâche notée, PR à faire
ensuite) : même méthode. Un agent ne sait rien du projet en dehors de ce qu'on lui
écrit ; le contexte doit donc se suffire à lui-même, sans aucune donnée réelle.

## Une mise en garde

Une bonne demande ne dispense pas de comprendre ce qui est construit : relire le plan,
puis le code, reste indispensable (voir `docs/guide-git.md`, étape 3).

## Sources d'inspiration

Idées réécrites avec nos mots ; merci à leurs auteurs pour leur travail et leur partage.

- Série vidéo « How To Become a 10x AI-Native Developer » de @youraveragetechbro
  (épisode 6) : la demande en trois parties, et la mise en garde finale.
- pstack de Lauren Tan (`cursor/plugins`, licence MIT) : la reformulation de la demande.
