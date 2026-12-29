# 🧹 FICHE — « RIEN D'INUTILE EN EVANA »

![statut](https://img.shields.io/badge/statut-structure-blue) ![règle](https://img.shields.io/badge/inutile-refus%C3%A9%20avec%20certitude-red) ![algo](https://img.shields.io/badge/logique%20algorithmique-jamais%20cass%C3%A9e-green) ![tests](https://img.shields.io/badge/tests-apr%C3%A8s%20la%20structure-lightgrey)

> Ambition (SASORI) : qu'on dise « en EVANA, rien d'inutile ». Un langage qui refuse le superflu **avec preuve**, jamais « à vue de nez ». Déjà refusés : variable/constante/fonction/procédure/paramètre/import inutilisés, code après `retourne`, `x = x`, boucle `pour` qui ne s'exécute jamais, `entier(x)` sur un entier, `lire` jamais exploité.

## ⚖️ Décisions

| # | Décision | Pourquoi |
|---|---|---|
| K1 | **Une passe dédiée** : `SEMANTIQUE/semantique_inutile.py` (mixin `semantique_inutile`, ≤ 200 lignes) | un seul endroit pour tout le « zéro inutile » ; les anciens contrôles restent où ils sont |
| K2 | La passe s'exécute **après** l'analyse normale (avant la règle Go des imports) | les vraies erreurs (types, noms) passent avant les remarques de style ; les types sont connus |
| K3 | **Règle d'or : une règle ne se déclenche que si l'inutilité est certaine** (preuve locale) | un faux positif casserait la logique algorithmique : pire que de laisser passer |
| K4 | **Liste blanche, jamais refusée** : `pour i` dont `i` n'est pas utilisé (répéter n fois) ; accumulateur `s ← 0` puis boucle qui lit `s` ; drapeau `trouve ← faux` avant boucle ; échange par variable temporaire ; `répéter … lire … jusqu'à valide` | idiomes normaux de l'algorithmique scolaire |
| K5 | Messages **FR // EN 🚫**, tous dans le dict `MESSAGES_INUTILE` en haut du fichier | une seule place à relire ; « Vrais messages » ci-dessous |
| K6 | Chaque famille a un **interrupteur** dans `TYPES_CREER/__config.py` (`INUTILE_ACTIFS`, tout à `True`) | les tests destructeurs coupent une famille pour prouver que leur test échoue |
| K7 | Garde-fou D1 : les **102 exos** (surtout 1–69) doivent rester verts | si un exo déclenche une règle, on réexamine la règle, pas l'exo |
| K8 | Ajout **famille par famille**, `-f` vert entre chacune | une régression = une seule famille à regarder |
| K9 | Le parcours (descendre dans `alors`/`sinon`/branches/corps de boucles) est écrit **une fois** ; les familles ne parcourent rien | pas de code dupliqué |
| K10 | Pas de test écrit avant la structure ; ensuite **chaque famille = 1 test qui passe + 1 test qui échoue** | demande de SASORI |

## 🧱 Les 5 familles (dans l'ordre)

| # | Famille | Refusé (certain) | Jamais refusé |
|---|---|---|---|
| F1 | `expressions` | `x + 0`, `0 + x`, `x - 0`, `x * 1`, `1 * x` (littéral **entier**) ; `b = vrai`, `b <> faux`… ; `non non b` | `x + 0.0` (change entier en réel) ; `x / 1`, `x div 1`, `x ^ 1` (types) ; `0 - x` |
| F2 | `conditions` | `si vrai`, `si faux`, `tant que faux`, `si 1 < 2` (condition 100 % constante) | `tant que vrai` avec sortie par `retourne` ; `répéter … jusqu'à faux` |
| F3 | `branches` | `si … alors` sans instruction ; `sinon` vide | — |
| F4 | `cas` | deux branches avec la **même valeur littérale** dans un `cas` | — |
| F5 | `valeurs` | valeur perdue : `x ← 1` puis `x ← 2` dans le **même bloc**, aucune lecture de `x` entre les deux (ni appel qui pourrait la lire si `x` est globale) | tout ce qui traverse une boucle ou un `si` (on ne devine pas) |

## 🗣️ Vrais messages (prêts à copier)

```python
MESSAGES_INUTILE = {
 "neutre":   lambda op, v: f"Opération inutile : '{op} {v}' ne change pas la valeur // Useless operation: '{op} {v}' does not change the value 🚫",
 "bool_cmp": lambda ecrit: f"Comparaison inutile avec un booléen : écrivez directement '{ecrit}' // Useless comparison with a boolean: write '{ecrit}' directly 🚫",
 "non_non":  lambda: "Double négation inutile : 'non non x' vaut 'x' // Useless double negation: 'non non x' equals 'x' 🚫",
 "cond_cte": lambda val: f"Condition toujours {'vraie' if val else 'fausse'} : elle est inutile // Condition always {'true' if val else 'false'}: it is useless 🚫",
 "vide":     lambda mot: f"Branche '{mot}' vide : elle est inutile // Empty '{mot}' branch: it is useless 🚫",
 "cas_rep":  lambda v: f"La valeur {v} apparaît deux fois dans ce 'cas' // The value {v} appears twice in this 'cas' 🚫",
 "perdue":   lambda nom: f"La valeur donnée à '{nom}' est écrasée avant d'être lue // The value given to '{nom}' is overwritten before being read 🚫",
}
```

## 🪜 Étapes

| Étape | Contenu | Point de contrôle |
|---|---|---|
| 1 | Squelette : fichier + mixin + accroche + interrupteurs (aucune famille) | `-f` identique à avant (rien de cassé) |
| 2 | F1 `expressions` | les cas « refusé » refusés, `x + 0.0` et `x / 1` acceptés, 102 exos verts |
| 3 | F2 `conditions` | idem |
| 4 | F3 `branches` puis F4 `cas` | idem |
| 5 | F5 `valeurs` (la plus délicate) | idem + liste blanche K4 vérifiée à la main |
| 6 | **Pause tests** : phase `fonctionnalites` + 1 passe / 1 échec par famille | coupure de chaque interrupteur → son test échoue |
