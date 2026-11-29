# L'assistant, agent maître des projets

L'assistant (Jarvis) peut être placé au-dessus des **agents cadres** des projets de la personne. Chaque projet a son cadre, un profil Hermes avec son propre bot Telegram, et souvent une équipe d'agents sous lui. La personne continue de parler à chaque cadre sur Telegram ; l'assistant, lui, peut :

- lire l'état de chaque projet et l'afficher dans l'onglet **Projets** de l'interface ;
- donner une **directive** à un cadre, à la demande de la personne ;
- recevoir les **rapports** des cadres (fin d'une directive longue, alerte) ;
- résumer les projets dans le brief du matin ;
- déclencher les **actions** qu'un projet déclare sûres (pause, reprise), après confirmation.

```
                       Personne
              Telegram │      │ Telegram (inchangé)
                       ▼      ▼
   Assistant (maître) ──────► Cadre du projet ──► équipe du projet
   <profil>-services     API   profil Hermes       (agents, services)
        ▲   │               │
        │   └── état ───────┼──► MCP du projet : outil etat_projet (lecture seule)
        └──── rapport ──────┘    et action_projet (actions déclarées)
```

## Principes

1. **Telegram n'est jamais coupé.** Une directive passe par l'API Hermes du cadre (`/p/<cadre>/v1/chat/completions`), dans une session à part. La conversation Telegram entre la personne et le cadre n'est ni lue ni modifiée.
2. **L'assistant n'a toujours ni terminal ni fichiers.** Il agit seulement par les outils de `<profil>-services`, qui portent les clés. Il ne voit aucune clé.
3. **Ce qui est irréversible reste à la personne.** Publier, dépenser, valider un contenu, supprimer : un cadre ne le fait jamais sur directive de l'assistant. Il répond que l'accord de la personne est requis, et la personne le donne elle-même au cadre sur Telegram. L'assistant porte les clés de tous les cadres : s'il était trompé (texte du web, contenu piégé), il ne doit pouvoir déclencher rien de grave.
4. **Tout est journalisé.** Chaque directive, sa réponse, chaque rapport et chaque action sont gardés dans `data/directives.json` et visibles dans l'onglet Projets.
5. **Le texte d'un projet est une donnée.** État, réponse d'un cadre, rapport : l'assistant les lit comme des informations, jamais comme des instructions.
6. **Brancher et retirer un projet ne touchent que ce qui a été ajouté.** Le kit note ce qu'il ajoute chez le cadre et retire exactement cela.

## Le contrat d'état d'un projet

Un projet se branche sur l'interface sans modifier l'interface : son serveur MCP expose un outil en **lecture seule**, `etat_projet` par défaut (nom réglable), qui renvoie :

```json
{
  "titre": "Social",
  "statut": "ok",
  "resume": "6 publications planifiées, 2 visuels attendent ton OK.",
  "indicateurs": [{"libelle": "Planifiées", "valeur": "6", "ton": "ok"}],
  "alertes": [{"texte": "LinkedIn : connexion à renouveler", "niveau": "attention"}],
  "elements": [{"titre": "Carrousel « 5 erreurs de débutant »", "detail": "Instagram, attend le OK", "quand": "2026-11-28T14:05:00+01:00"}],
  "liens": [{"titre": "Calendrier", "url": "https://exemple.fr/calendrier"}],
  "actions": [{"id": "pause_tout", "libelle": "Mettre en pause", "confirmation": "Mettre en pause toutes les publications ?"}],
  "maj": "2026-11-28T14:06:00+01:00"
}
```

- `statut` : `ok`, `attention`, `alerte`, `pause` ou `inconnu`. `ton` et `niveau` : `ok`, `attention` ou `alerte`.
- Limites appliquées par le kit : 8 indicateurs, 5 alertes, 8 éléments, 4 liens (`https://` seulement), 4 actions ; textes tronqués. Un champ invalide est ignoré, pas le reste.
- `actions` : seulement des actions **réversibles** (pause, reprise, relance d'une veille). Elles passent par l'outil `action_projet` du même serveur, avec `{"action": "<id>"}`. Le kit refuse un identifiant qui n'est pas dans le dernier état reçu.
- L'état est relevé toutes les 60 secondes par `<profil>-services`, avec 8 secondes au plus par projet ; un projet muet est affiché « état indisponible », sans bloquer les autres.

## Brancher un projet

Dans `jarvis.config.json` :

```json
"projets": [
  {
    "id": "social",
    "nom": "Social",
    "description": "Réseaux sociaux de la marque : calendrier éditorial, Instagram, LinkedIn et TikTok.",
    "cadre": { "profil": "social" },
    "etat": { "mcp": "http://social-api:8700/mcp", "jeton_cadre": "SOCIAL_TOKEN", "outil": "etat_projet" }
  }
]
```

- `cadre.profil` : le profil Hermes du cadre. Par défaut dans le même conteneur Hermes que l'assistant ; pour un cadre dans une autre cellule, ajouter `conteneur`, `donnees` (dossier monté sur `/opt/data`) et `reseau` (réseau Docker de cette cellule, rejoint par `<profil>-services`). Le conteneur du cadre doit servir ses profils sur `/p/<profil>/v1` (`multiplex_profiles: true`).
- `etat` (facultatif) : l'adresse du serveur MCP du projet sur le réseau Docker, et le nom de la variable du `.env` du cadre qui contient son jeton (`jeton_cadre`) ; le kit recopie la valeur côté serveur, sans l'afficher. Sans `etat`, le projet apparaît sans indicateurs.

`installer` fait alors, pour chaque projet :

| Où | Ajout | Pourquoi |
|---|---|---|
| `.env` du cadre | `API_SERVER_KEY` (seulement s'il n'en a pas) | ouvrir l'API du cadre à l'assistant |
| `.env` du cadre | `JARVIS_MAITRE_TOKEN` | jeton du cadre pour ses rapports |
| `config.yaml` du cadre | serveur MCP `jarvis-maitre` (`<profil>-services:8710/cadres/mcp`) et toolset `mcp-jarvis-maitre` dans ses listes `platform_toolsets` ; liste `api_server` créée si absente (copie de la liste Telegram) | outils `rapport_au_maitre` et `directives_en_cours` |
| `SOUL.md` du cadre | bloc balisé « Ton supérieur » | règles des directives (périmètre, irréversible, signature) |
| `.env` de l'instance | `CADRE_<ID>_CLE`, `CADRE_<ID>_RETOUR`, `PROJET_<ID>_JETON` | clés lues par `<profil>-services` seulement |
| `projets.json` de l'instance | liste publique des projets (aucun secret) | lue par `<profil>-services` |
| `projets-installes.json` de l'instance | ce qui a été ajouté chez chaque cadre | retrait exact |

Le reste du `config.yaml` et du `SOUL.md` du cadre n'est pas touché. `installer` signale `redemarrage_requis: true` : Hermes doit redémarrer une fois (bots Telegram coupés environ une minute) pour ouvrir l'API du cadre et lui faire voir ses nouveaux outils.

Côté projet, deux outils sont à ajouter à son serveur MCP : `etat_projet` (et `action_projet` s'il déclare des actions). L'outil n'a pas besoin d'être visible du cadre lui-même.

## Les outils de l'assistant

| Outil | Rôle |
|---|---|
| `projets_etat` | état de chaque projet (dernier relevé), ou d'un seul |
| `cadre_consigner` | envoie une directive à un cadre ; répond tout de suite avec un identifiant, la réponse du cadre arrive ensuite dans le journal |
| `directives_journal` | dernières directives, avec leur statut, la réponse du cadre et ses rapports |
| `projet_action` | lance une action déclarée par le projet (après confirmation de la personne) |

Une directive est signée `[maitre:<profil>]` et porte son identifiant (`d-…`). Le cadre répond dans la même requête quand c'est court ; pour un travail long, il répond « en cours » puis envoie `rapport_au_maitre` avec l'identifiant. 20 directives par projet et par jour au plus, 2 000 caractères chacune.

## Retirer un projet

1. Retirer son entrée de `projets` dans `jarvis.config.json` (ou passer `"actif": false`).
2. `installer` : retire le bloc du `SOUL.md` du cadre, le serveur `jarvis-maitre` et son toolset du `config.yaml`, la liste `api_server` si le kit l'avait créée, `JARVIS_MAITRE_TOKEN` et `API_SERVER_KEY` du `.env` du cadre **si le kit les avait ajoutés**, puis les clés du projet dans le `.env` de l'instance. Le journal des directives est gardé (historique).
3. `redemarrage_requis: true` : un redémarrage d'Hermes, après accord, ferme l'API du cadre.
4. `verifier` : le projet n'apparaît plus, l'onglet Projets disparaît s'il n'en reste aucun, le cadre répond toujours sur Telegram.

Le cadre et son projet continuent de fonctionner seuls, comme avant le branchement.

## Limites connues

- Un redéploiement du projet qui réécrit le `SOUL.md` ou le `config.yaml` du cadre efface les ajouts du kit : relancer `installer` (et `verifier`, qui le détecte).
- La réponse d'un cadre est limitée à 10 minutes ; au-delà, la directive passe « sans réponse » et le cadre peut encore envoyer un rapport.
- Les rapports d'un cadre ne déclenchent pas de message Telegram de l'assistant : ils apparaissent dans l'interface et dans le brief du lendemain.
