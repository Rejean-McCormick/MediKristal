# Profil privé « Épisode de soins » 1.0

Le profil représente une consultation ou un problème suivi. Il s’appuie sur la recette de conception `dossier-medical` d’Arketype. **ARK-19** (`dossier-suivi`) structure le dossier. **ARK-11** situe la chronologie. **ARK-08** réserve la structure des hypothèses, résultats et décisions. À cette version, les éléments cliniques issus de protocoles sont explicitement non évalués.

## Source et contrat

MediKristal utilise PostgreSQL comme source de référence. Les recueils vivent dans `mk_entities`, type `EpisodeIntake`. Leurs instantanés successifs sont conservés dans `mk_entity_revisions`. La projection est recalculée à la lecture à partir de la révision demandée. Une empreinte SHA-256, calculée par la fonction canonique de MediKristal, identifie le contenu sans l’empreinte elle-même. Il n’y a aucune migration ni deuxième stockage d’épisode dans cette livraison.

Le [contrat JSON](../contracts/episode-de-soins.schema.json) décrit le format 1.0. Le format est une projection MediKristal du profil Arketype. Sa matérialisation en artefact natif Kristal et sa qualification dans le Framework restent à établir. Le téléchargement n’active aucune publication.

| Section | Contenu en 1.0 |
|---|---|
| Episode | Identifiant stable, révision et version du catalogue. |
| Observations | Motifs déclarés, état non précisé le cas échéant, version du catalogue, rôle source, heure d’enregistrement et révision d’origine. |
| Chronologie | Ajouts, retraits et changements d’état de reprise. Le dossier source contient les révisions complètes. |
| Évaluation | État `not_assessed`, référence de protocole absente, hypothèses, résultats et décision non renseignés. |
| Reprise | État courant et dates d’événements disponibles. |

## Lecture et confidentialité

`GET /api/v2/intake/episodes/{id}/casefile` utilise la révision courante. `?revision=2` relit une révision précise, si elle existe. La route exige `episode:read`, `episode:export` et l’accès à l’épisode. Une lecture est auditée. Le cache HTTP est désactivé. Le JSON devient un fichier local uniquement si l’utilisateur choisit de le télécharger. Conserver ce fichier dans un espace à accès restreint.

## Questionnaire clinique à intégrer

Quand un protocole validé sera raccordé, chaque réponse devra référencer l’identifiant et la version de la question et du protocole Hospital Ops. Le dossier source doit distinguer une réponse déclarée, une observation professionnelle, une mesure et une inférence. Conserver l’origine, l’horodatage, la révision corrigée et les états sans réponse, inconnus et non mesurés. Hospital Ops porte les procédures. Il ne reçoit pas les réponses individuelles dans le cadre de ce profil.
