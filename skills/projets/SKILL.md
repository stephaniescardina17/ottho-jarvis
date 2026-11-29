---
name: projets
description: Branche, ajuste ou retire un projet piloté par l'assistant installé par ottho-jarvis - l'assistant devient l'agent maître au-dessus de l'agent cadre du projet (profil Hermes avec son bot Telegram) - état du projet dans l'onglet Projets de l'interface, directives aux cadres, rapports, actions réversibles. Déclencheurs - brancher un projet sur Jarvis, Jarvis pilote mes agents, retirer un projet du dashboard, agent maître, agent cadre.
argument-hint: "[profil] [projet]"
---

# Projets et agents cadres

Applique **[les règles permanentes](../../references/regles.md)** et lis **[la conception](../../references/maitre-cadres.md)** avant d'agir. Lanceur : `bash .ottho-jarvis/jarvis` (sinon étape 0 du skill `installer`). Un projet branché ne coupe jamais le lien Telegram entre la personne et son cadre.

## Brancher un projet

1. **Constater**, en lecture seule : le profil Hermes du cadre existe (`hermes profile list` via le skill `statut`), ses toolsets (`platform_toolsets` de son `config.yaml`, valeurs masquées), son serveur MCP de projet (adresse interne, nom de la variable de son jeton dans le `.env` du cadre : **nom seulement**, jamais la valeur).
2. **Côté projet** : son serveur MCP doit exposer `etat_projet` (lecture seule) et, s'il propose des boutons, `action_projet` (actions réversibles seulement), selon le contrat de la conception. Sinon, le projet apparaît sans indicateurs. Ce changement se déploie avec la procédure du projet lui-même.
3. **Configuration** : ajoute l'entrée dans `projets` de `.ottho-jarvis/<profil>.config.json` (`id`, `nom`, `description`, `cadre.profil`, `etat.mcp`, `etat.jeton_cadre`). `bash .ottho-jarvis/jarvis apercu .ottho-jarvis/<profil>.config.json`, puis montre le bloc ajouté au cadre (`.ottho-jarvis/apercu/cadres/<id>.md`) et la section « Tes projets » de la personnalité.
4. **Plan écrit et accord** (skill `changement` de ottho-hermes-vps si la personne l'utilise) : ce qui change chez le cadre (tableau de la conception), la coupure (redémarrage d'Hermes, bots Telegram coupés environ une minute), le retour arrière (retirer le projet de la configuration, puis `installer` ; ou la sauvegarde automatique de l'installateur, qui contient aussi les fichiers du cadre).
5. Après le oui :
   ```bash
   bash .ottho-jarvis/jarvis envoyer-config .ottho-jarvis/<profil>.config.json <profil>
   bash .ottho-jarvis/jarvis run installer /opt/ottho-jarvis/instances/<profil>/jarvis.config.json
   ```
   `redemarrage_requis: true` est attendu : `bash .ottho-jarvis/jarvis run redemarrer-hermes <profil>` seulement après l'accord sur la coupure.
6. **Vérifier** : `bash .ottho-jarvis/jarvis run verifier <profil>` (bloc dans le SOUL du cadre, serveur `jarvis-maitre`, API du cadre joignable avec sa clé, outils de rapport vus par le cadre) et `bash .ottho-jarvis/jarvis run projets <profil>`. Puis, avec la personne :
   - l'onglet **Projets** de l'interface montre le projet (statut, indicateurs, alertes) ;
   - elle demande à l'assistant « demande à l'agent <nom> de … » : la directive et la réponse apparaissent dans « Directives » ;
   - elle écrit à son cadre sur Telegram : il répond comme avant.

## Ajuster

Nom, description, adresse de l'état : modifier la configuration, puis `installer` (pas de redémarrage d'Hermes si seuls ces champs changent). L'apparence de l'onglet se règle dans `kit/web/` (aperçu local : `?projets` dans l'adresse de la maquette). Le contenu d'un panneau (indicateurs, alertes, actions) se règle dans l'outil `etat_projet` du projet.

## Retirer un projet

1. Retirer son entrée de `projets` (ou `"actif": false`), `apercu`, plan, accord.
2. `envoyer-config`, puis `run installer` : l'installateur retire chez le cadre exactement ce qu'il avait ajouté (bloc du SOUL, serveur `jarvis-maitre` et son toolset, liste `api_server` s'il l'avait créée, `JARVIS_MAITRE_TOKEN`, et `API_SERVER_KEY` seulement s'il l'avait créée), puis les clés du projet dans l'instance. Le journal des directives est gardé.
3. `redemarrer-hermes` après accord (`redemarrage_requis: true`).
4. `run verifier` et `run projets` : le projet n'apparaît plus, l'onglet Projets disparaît s'il n'en reste aucun ; la personne vérifie que son cadre répond toujours sur Telegram.

## Garde-fous

- Ne jamais lire ni afficher une valeur du `.env` d'un cadre : l'installateur recopie les clés côté serveur.
- Un projet ne déclare dans `actions` que des actions réversibles (pause, reprise) ; publier, dépenser, valider ou supprimer restent à la personne, sur Telegram, auprès du cadre.
- Un redéploiement du projet qui réécrit le `SOUL.md` ou le `config.yaml` du cadre efface les ajouts : `verifier` le signale, relancer `installer`.
