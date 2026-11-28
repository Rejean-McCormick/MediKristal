# Atelier Épisodes 2.1

Ouvrir un épisode et choisir un motif de simulation. Après la question sur le signal d’urgence fictif, la fiche demande seulement ce qui peut changer la suite du motif. Une réponse incertaine ou un motif hors périmètre mène à une revue. Les faits déjà renseignés sont réutilisés. Les réponses passées sont consultables sous **Observations consignées**.

Lorsque des examens sont proposés, choisir une option disponible. L’écran se réévalue après la réception d’un résultat du **Laboratoire simulé**. Sous **Résultats**, **Corriger le résultat** consigne une nouvelle version et remet la décision précédente en revue.

## Contrat et périmètre

Le graphe de simulation figure dans `backend/medikristal/episode_pathway.json`. Le serveur valide sa structure au chargement et épingle le paquet exact à l’épisode. Aucun changement de schéma SQL n’est requis. Les épisodes existants conservent leur version. L’API d’ouverture sous `/api/v2` prend un `reason_code` facultatif et des `initial_observations` lorsque le motif est renseigné.

```json
{"title":"Épisode de simulation","reason_code":"general","initial_observations":{"alarm":"absent"}}
```

Un ancien client qui envoie seulement `title` continue d’utiliser la version 1. Le nouveau parcours utilise des branches fictives et des hypothèses économiques de simulation. La référence Hospital Ops ouvre la source documentaire et n’autorise aucun acte clinique.

| Exigences | Vérification |
| --- | --- |
| MK-003, MK-007, MK-027 | La question suit le motif. Les observations déjà connues évitent une nouvelle saisie. |
| MK-008, MK-009, MK-026 | La capacité modifie les choix d’examen et l’examen indisponible est refusé. |
| MK-007, MK-011, MK-028 | La correction rouvre l’épisode et préserve la décision signée pour revue. |
