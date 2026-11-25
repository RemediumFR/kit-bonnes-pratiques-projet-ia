# Conformité et aspects légaux

Obligations légales et réglementaires à couvrir avant le premier client. Complète
`docs/plan-et-decisions.md`. Les mesures techniques de sécurité et les incidents sont
dans `docs/securite.md`.

À lire avant toute fonctionnalité qui collecte, conserve ou transmet des données
personnelles, et avant tout engagement contractuel avec un client. À mettre à jour à
chaque obligation identifiée, couverte ou close.

Frontière avec `docs/securite.md` : quand la loi impose une mesure de sécurité,
l'obligation est décrite ici et sa mise en œuvre technique là-bas, chacune renvoyant
à l'autre.

Dernière mise à jour : JJ/MM/AAAA.

## À couvrir avant le premier client

- **RGPD** : rôle exact selon l'architecture (responsable de traitement ou
  sous-traitant), registre des traitements, liste des sous-traitants, procédure de
  violation de données (mise en œuvre technique : `docs/securite.md`), durées de
  conservation (souvent fixées par la réglementation du secteur), droits des
  personnes ; aide à l'analyse d'impact (AIPD) à fournir aux clients qui doivent
  la mener sur leur usage du logiciel.
- **Réglementations du secteur** : <à adapter : obligations propres au métier des
  clients (par exemple lutte contre le blanchiment, santé, finance).>
- **Réglementations à surveiller** : DORA (clauses exigées par certains clients du
  secteur financier), AI Act (obligations de transparence si le produit utilise une
  IA).
- **Commercial** : contrat avec engagement de service (SLA), conditions générales
  d'utilisation, mentions légales, politique de confidentialité, responsabilité
  civile professionnelle, assurance cyber, facturation électronique.
