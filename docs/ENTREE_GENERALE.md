# Entrée générale de MediKristal

Ouvrir **/episodes**. Les huit raccourcis et **Toutes les catégories** donnent accès à vingt familles et 146 motifs. **Aidez-moi à choisir** propose des régions et des situations. **Je ne sais toujours pas** conserve un motif non précisé. La sélection de plusieurs motifs reste dans un seul épisode. Les chemins alternatifs convergent vers un même identifiant. Les motifs sont cliquables et révisables.

**Préparer le résumé** enregistre le recueil. **Mes recueils** permet de le rouvrir. Choisir **Dossier d’épisode privé** dans le résumé pour voir la révision, les observations déclarées et la chronologie. Les lecteurs qui ont le droit d’export peuvent télécharger cette vue structurée. Voir [Profil Épisode de soins](EPISODE_DE_SOINS.md).

**Atelier de simulation** ouvre l’ancien parcours à `/episodes?atelier=1`. Les liens historiques avec un identifiant dans le fragment y sont redirigés.

## Reprise

| Rôle | Accès |
|---|---|
| Atelier local | Saisie et recueil privé sur le poste avec des cas fictifs. |
| Auteur authentifié | `episode:read` et `episode:collect`. Le droit `episode:intake-submit` autorise la transmission à la file du même tenant. |
| Équipe de reprise | `episode:read` et `episode:intake-review`. Le responsable est distinct de l’auteur. |

**En attente d’accusé de réception** précède **Reçu**. **Pris en charge** exige une action distincte. La correction d’un dossier transmis replace la nouvelle révision en attente en conservant son attribution. Le mode local sert à l’essai sur un poste et ne transmet aucun dossier. Les contraintes d’idempotence et de révision du socle s’appliquent à chaque écriture de recueil.

Le contrat opérationnel se consulte à `/api/v2/intake/openapi.json`. Les vérifications règlent la saisie, les droits, l’historique et la reprise. L’orientation clinique automatisée reste inactive.
