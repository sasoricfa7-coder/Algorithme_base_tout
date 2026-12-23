# 🧪 Pack de non-régression — LISTES

![listes](https://img.shields.io/badge/listes-6%20niveaux-blue) ![exos](https://img.shields.io/badge/exos-14%20nouveaux-green) ![cas](https://img.shields.io/badge/cas-250%20%2B%209%20stress%20%2B%20250%20al%C3%A9atoires-red)

## 📦 Installation (à la racine du dépôt `mon_langage_propre/`)

| Fichier du zip | Où | Action |
|---|---|---|
| `lance_test.py` | racine | remplace l'ancien |
| `.TEST/8_listes/` | `.TEST/` | nouveau dossier : `exo70` à `exo83` (+ `.in`) |
| `.TEST/refs/` | `.TEST/` | nouveau dossier : une référence Python indépendante par exo |

Les exos sont ramassés automatiquement (`.TEST/*/exo*.algo`) : ils passent donc aussi dans **nominal, entrées bizarres et mutations**.

## ▶️ Lancer

| Commande | Ce que ça fait | Durée |
|---|---|---|
| `python3 lance_test.py -f` | 82 exos + listes niveaux 1-4 | ~15 s |
| `python3 lance_test.py --phase listes` | listes niveaux 1-4 + 40 programmes aléatoires | ~7 s |
| `python3 lance_test.py -d --phase listes` | + stress + 250 programmes aléatoires | ~15 s |
| `python3 lance_test.py -d` | tout | ~6 min |

## 🔥 Les 6 niveaux (de plus en plus destructeur)

| Niveau | Nom | Contenu |
|---|---|---|
| 1 | Nominal | tout ce qui doit marcher, sortie exacte (natives, crochets, négatifs, interpolation, promotion en réel) |
| 2 | Limites | bornes exactes (`-len`, `len-1`, `len`), liste vide, 1 élément, indice 10^18, au-delà de 64 bits, `lire(n[i])` |
| 3 | Abus | types, arités, `()`/`[]` mélangés (K4/K5/K6), natives employées comme valeurs, opérateurs sur une liste, déclarations absurdes. Une erreur de **typage** doit être levée **avant** l'exécution (le test écrit `Ecrire("AVANT")` au début et vérifie qu'il n'apparaît pas) et être **bilingue** |
| 4 | Copies | `b ← a` indépendant (ajouter, inserer, supprimer, trier, vider, élément), boucles, chaînes de copies, tableaux |
| 5 | Stress (`-d`) | 20 000 ajouts, 2 000 insertions en tête, tri de 5 000, affichage de 3 000 éléments |
| 6 | Différentiel | programmes **aléatoires** (jusqu'à 25 opérations, indices volontairement hors bornes) comparés à un **modèle Python** : la sortie ET le fait de lever une erreur doivent coïncider |

## 🚦 Catégories du bilan

| Catégorie | Bloque le build ? | Sens |
|---|---|---|
| `LISTES_NON_RESPECTE`, `LISTES_DIFFERENTIEL`, `LISTES_STRESS`, `CRASH_PYTHON_LISTES` | ✅ oui | régression ou bug |
| `LISTES_MESSAGE_FR_SEUL` | ❌ non (affiché) | message sans `// English` |
| `LISTES_A_DECIDER` | ❌ non (affiché) | comportement qui attend **ta** décision (voir ci-dessous) |

## ⚖️ Décisions à prendre (`LISTES_A_DECIDER`)

| # | Cas | Aujourd'hui | Je propose |
|---|---|---|---|
| D1 | `si FAUX et n[5] = 1` / `si VRAI ou n[5] = 1` | les deux côtés sont évalués → erreur d'indice | **court-circuit** (sinon `tant que p < longueur(L) et L[p] <= x` est impossible) |
| D2 | `si longueur(n) > 0 et n[0] = 1` sur liste vide | erreur d'indice | idem D1 |
| D3 | `trier` sur liste de booléens | accepté | refusé (« pas d'ordre sur les booléens ») |
| D4 | liste seulement alimentée par `ajouter`, jamais lue | acceptée | bloquée « jamais utilisée » |
| D5 | `Ecrire(n)` avec `1000` dedans | `[1000]` ou `[1_000]` selon la correction du bug d'affichage ci-dessous | `[1_000]` comme `Ecrire(1000)` (même `formater`) |
| D6 | `liste` en paramètre de fonction | « liste type non pris en charge » (volontaire ?) | à décider avant `pour chaque` |

## 🐞 Bug trouvé par ce pack : affichage d'une liste

`Ecrire(r)` affiche la liste avec le `str()` de Python, donc :
`[True]`, `[0.30000000000000004]`, `[1e+34]`, `[-0.0]` — alors que `Ecrire(0.1 + 0.2)` affiche `0.3`.

### Correction (3 endroits)

**1.** 📁 `EVANA/INTERPRETEUR/interpreteur_base.py` → classe de `formater`
📍 Repère : juste **avant** `def aide_moi(self, type_):`, ajoute la méthode :
```python
    def texte_valeur(self, valeur) -> str:
        """Texte d'une valeur pour l'affichage ; une liste est affichée élément par élément."""
        if isinstance(valeur, bool):
            return "VRAI" if valeur else "FAUX"
        if isinstance(valeur, (int, float)):
            return self.formater(valeur)
        if isinstance(valeur, list):
            return "[" + ", ".join(repr(v) if isinstance(v, str) else self.texte_valeur(v) for v in valeur) + "]"
        return str(valeur)
```

**2.** 📁 `EVANA/INTERPRETEUR/interpreteur_io.py` → méthode `executer_ecrire`
📍 Repère : dans la boucle `for arg in inst.arguments:`, le bloc `elif isinstance(valeur, (int, float)):` / `morceaux.append(self.formater(valeur))`. Juste **après**, avant le `else:`, ajoute :
```python
            elif isinstance(valeur, list):
                morceaux.append(self.texte_valeur(valeur))
```

	**3.** 📁 `EVANA/INTERPRETEUR/interpreteur_expressions.py` → méthode `evaluer_expression`, branche `if isinstance(un_cas, Interpolation):`
📍 Repère : `elif isinstance(val, (int, float)):` / `morceaux.append(self.formater(val))`. Juste **après**, avant le `else:`, ajoute :
```python
                elif isinstance(val, list):
                    morceaux.append(self.texte_valeur(val))
```
✅ Vérifié sur une copie : les 5 cas d'affichage passent au vert.

## 🔎 Autres observations (pas des tests rouges)

| Observation | Détail |
|---|---|
| `lire(n[0])` saisie invalide | le message dit « n est un entier… » alors que c'est un élément de liste |
| `U ← T` (tableaux) et `a ← a` | refus voulus (« Go ») mais **messages en français seulement** → `LISTES_MESSAGE_FR_SEUL` |
| `lance_test.py --phase nominal` | trouvait 0 exo (le mot `nominal` était pris pour un dossier) → corrigé |

## 📚 Les 14 exos

| Exo | Sujet | Ce qu'il verrouille |
|---|---|---|
| 70 | stats d'une liste | boucle, `longueur`, max/min |
| 71 | pairs / impairs | deux listes, affichage `[]` |
| 72 | inverser | indices négatifs `L[-i]` |
| 73 | sans doublons | `contient` |
| 74 | insertion triée | `inserer` |
| 75 | pile | `L[-1]`, `supprimer(L, -1)` |
| 76 | file | `L[0]`, `supprimer(L, 0)` |
| 77 | mots triés | liste de chaînes, `trier`, `position` |
| 78 | copie à l'affectation | `b ← a` |
| 79 | liste de réels | promotion `7 → 7.0` |
| 80 | crible d'Ératosthène | écriture par indice |
| 81 | fusion de deux listes triées | lecture croisée |
| 82 | interpolation | `$n[0]`, `${n[-1]}`, `$n` |
| 83 | rotation | `supprimer` + `ajouter` |
