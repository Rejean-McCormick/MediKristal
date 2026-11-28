# MediKristal · Parcours unifié de démonstration

Cette livraison réunit le code du checkout de référence, le catalogue de recueil compatible avec les motifs des packs d’accueil et la boucle synthétique. Le dossier est une installation autonome issue du socle public `bf6e47f`. Elle avance dans le même épisode depuis le nouvel accueil jusqu’à la réévaluation et la signature de la décision fictive.

## Démarrer sous Windows

Après extraction du ZIP, ouvrir Docker Desktop et lancer depuis le dossier extrait.

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\Start-MediKristal.ps1 -Port 8002 -ProjectName medikristal-unifie
```

Utiliser `http://127.0.0.1:8002/episodes`. Le nom de projet distinct donne un volume de test indépendant. Le lanceur conserve son projet et son port antérieurs lorsqu’il est appelé sans options. Le dossier frère de référentiels peut être utilisé par la commande existante. Les parcours assumant des données fictives sont identifiés dans l’interface.

## Parcours vérifiable

1. Sous **Nouveau recueil**, sélectionner un ou plusieurs motifs, puis **Préparer le résumé**.
2. Choisir **Démarrer le parcours fictif**. MediKristal ajoute le protocole synthétique au recueil avec le même identifiant. Il demande un signal prioritaire simulé et les signes fictifs nécessaires. Pour la fixture où deux examens deviennent possibles, répondre **Non**, **Oui**, puis **Non**.
3. Autoriser **le test rapide**. La demande est d’abord en file. Le worker la prend en charge et enregistre l’accusé du faux Orgo. La fin de tâche se déclenche dans l’atelier par **Marquer la tâche simulée terminée**.
4. Sous **Laboratoire simulé**, transmettre un résultat **Positif**. Le moteur réévalue le dossier et présente les stratégies appropriées à la fixture. Autoriser l’examen de confirmation, terminer la tâche et transmettre un deuxième résultat **Positif**.
5. **Signer et clôturer**. Dans les résultats, ouvrir **Corriger le résultat**, choisir **Négatif** pour la confirmation et transmettre la correction. La décision antérieure reste consultable et le dossier indique qu’elle est à revoir.
6. **Revenir au dossier d’épisode privé** affiche la chronologie. L’export structuré porte le même identifiant et la révision courante.

Les symptômes du recueil ne produisent aucune inférence clinique. L’activation de l’atelier n’est accessible qu’au profil local ou aux dossiers d’exercice marqués via le droit `episode:simulate`. La signature de l’atelier lie une décision fictive à son auteur. Les rôles, autorisations et preuves spécifiques à un usage de soins réel restent à établir.

## Contrats et persistance

| Surface | Périmètre |
|---|---|
| `/api/v2/intake` | Catalogue 20 familles et 146 motifs, recueil et correction, revue humaine, activation du parcours fictif et projection privée. Le schéma généré est accessible à `/api/v2/intake/openapi.json`. |
| `/api/v2/episodes` | API historique de simulation étendue pour les épisodes unifiés. La commande `POST /api/v2/episodes/{id}/orders/{order_id}/task-completed` est propre à la simulation unifiée. La lecture exige l’accès au dossier. |
| Dossier « Épisode de soins » | La lecture via `/api/v2/intake/episodes/{id}/casefile` exige accès et droits `episode:read`, `episode:export`. Le paramètre `revision` permet une lecture historique. Le [profil JSON 2.0](../contracts/episode-de-soins-v2.schema.json) expose le parcours. La lecture 1.0 reste disponible pour les révisions de recueil sans parcours. |
| Stockage | Les recueils restent des `EpisodeIntake` dans le référentiel d’entités. Leurs instantanés, demandes liées, accusés du simulateur et résultats profitent des révisions et garde-fous du socle. Aucune migration de schéma propre à ce lot. |

Le commit d’une demande enregistre l’intention dans l’outbox. Le worker utilise l’inbox existante et n’applique son effet local qu’après avoir obtenu l’identifiant inséré. La tâche, la réception et le résultat restent distincts. Un arrêt sur exception avant commit annule aussi l’écriture de l’inbox. Après redémarrage, l’intention peut être retraitée. La comparaison de capacité s’exécute uniquement sur une étape où un examen peut être choisi. Les possibilités sont revérifiées sous verrou lors d’une autorisation.

Cette livraison fournit un double Orgo local. Un connecteur externe devra épingler l’identité des acteurs, le schéma, les reçus et la gestion des retours ambigus sur un contrat confirmé. Le code de cette livraison ne configure aucun service Orgo. Les protocoles validés pour un usage clinique, les retours de laboratoires réels, la matérialisation native Kristal et la qualification des sites demeurent des travaux distincts.

## Périmètre d’installation

Les sources intègrent les fonctionnalités vérifiées de ce checkout. Les variantes privées du pack Windows 2.1 ne sont pas incluses. Le lancement isolé permet de comparer le comportement avant toute bascule. La reprise des dossiers depuis une autre installation doit passer par une procédure validée pour sa version exacte.
