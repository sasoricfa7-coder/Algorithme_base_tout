# 📍 ÉTAT DU PROJET ET RESTE À FAIRE

![version](https://img.shields.io/badge/publi%C3%A9e-v0.0.0--PreAlpha-lightgrey) ![prochaine](https://img.shields.io/badge/pr%C3%A9paration-v0.1.0-blue) ![tests](https://img.shields.io/badge/tests%20-f-brightgreen)

> Mise à jour de ce fichier : à chaque changement d'état. Dernière vérification par l'assistant : **28 déc. 2026, commit `30d4ff7`**.

## 🧪 Santé des tests (vérifiée)

| Mode | Résultat |
|---|---|
| `-f` (≈ 26 s) | ✅ tout vert, sauf 2 `LISTES_A_DECIDER` (voir plus bas) |
| `-d` (≈ 52 min) | dernier bilan connu (avant les listes en paramètre) : voir « Reste à faire » |
| Exos | 102 exos `.TEST/*/exo*.algo` (+ `.in` + oracles `.TEST/refs/exoN.py`) |

> ⚠️ **À corriger tout de suite** : `lance_test.py` a été déplacé dans `.SCRIPT/`. Deux chemins sont restés sur l'ancien emplacement (voir `03_CARTE_DU_CODE_ET_TESTS.md`, section « Déplacement de lance_test.py »).

## ✅ Fait (depuis la PreAlpha)

| Domaine | État |
|---|---|
| Listes | `liste n: entier`, `[]`, indices négatifs, copie à l'affectation, 8 natives de liste + `inverser_liste`, `sous_liste`, `joindre_listes`, `somme`, `moyenne` |
| Listes en paramètre / retour | ✅ par valeur (`L: liste entier`, retour `: liste entier`, `n ← f(n)`) |
| Natives | package `EVANA/TYPES_CREER/NATIFS/` (chaînes, maths, aléatoire, listes, horaires) ; `racine` et `sqrt` y sont |
| Affichage | entiers `1_000`, réels 12 chiffres significatifs, pas de `nan`/`inf`/`-0.0`/notation scientifique, listes via `texte_valeur` |
| Messages | tableaux : « le tableau est de type X, ses éléments doivent suivre » ; taille 0/1/négative : messages précis |
| Tests | phases nominal, entrées, mutations, limites, sécurité, métier, saisie, natifs, listes (6 niveaux), moteurs, casse_moteurs, sans_moteur, aléatoire |

## 🔜 Reste à faire (ordre décidé)

| # | Tâche | Détail |
|---|---|---|
| 1 | 🧹 Chemins `lance_test.py` | cf. alerte ci-dessus |
| 2 | 🗣️ Messages FR // EN manquants | « paramètre jamais utilisé » (aussi : faute `utiliser`→`utilisé`), « Type de retour invalide », « ne garantit pas de retourne » |
| 3 | ⚖️ `LISTES_A_DECIDER` restants | `trier` sur booléens → **refuser** ; liste seulement alimentée par `ajouter` → **accepter** (supprimer le test) |
| 4 | 🔎 Triage `SUSPECT` du `-d` | natifs exos 84/85/92 : `nan/inf`, `-0.0`, `tout=True` (revérifier après le prochain `-d`) |
| 5 | 💥 Entrée géante | `lire` avec 999999999999999999999999999999 → `decimal.InvalidOperation` (exo87) : à revérifier, peut être corrigé |
| 6 | 🏷️ Paramètres nommés | **reporté** ; syntaxe conseillée `calcul(b: 3, a: 5)` (pas `<--`, déjà l'affectation) |
| 7 | 🔁 Plus tard | `pour chaque`, dictionnaire, ensemble, enregistrement ; docs à la publication |

## 📓 Journal (le plus récent en haut)

| Date | Événement |
|---|---|
| 2026-12-28 | Création de `SUIVI/`. `-f` vert hors 2 A_DECIDER. `lance_test.py` déplacé dans `.SCRIPT/` (chemins à corriger). |
| 2026-12-26 | Listes en paramètre / retour implémentées par SASORI (bug `UnboundLocalError` corrigé : initialiser `est_liste = False` et `retour_est_liste = False` dans le parseur). Pack de tests : exos 94–103 + 39 cas. |
| 2026-12-25 | Natives déplacées dans `NATIFS/` ; aucun test cassé. |
| 2026-12-22 | Pack listes (6 niveaux) et pack natifs installés. |
| 2026-12-16 | `contexte.txt` mis à jour (référence). |
