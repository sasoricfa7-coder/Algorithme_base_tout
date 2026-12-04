# 📖 Syntaxe d'EVANA

![Version](https://img.shields.io/badge/EVANA-0.0.0--PreAlpha-0A7BFF)
![Langue](https://img.shields.io/badge/langue-fran%C3%A7ais-081E44)
![Casse](https://img.shields.io/badge/casse%20et%20accents-ignor%C3%A9s-CADCEE?labelColor=081E44)

Ce document décrit ce que le langage accepte aujourd'hui. Il est vérifié contre l'interpréteur.

## 🔤 Conventions générales

| Règle | Détail |
|---|---|
| ✍️ Casse et accents | ignorés : `Debut`, `DEBUT`, `début` sont identiques |
| 📏 Une instruction par ligne | deux instructions sur la même ligne sont une erreur |
| 💬 Commentaires | s'ouvrent par `%` et se ferment par `%` |
| ➡️ Affectation | `←`, ou `<--` au clavier (jamais `<-`) |
| 🚫 Chaînage interdit | `a < b < c` et `a ← b ← c` sont refusés |
| 🧹 Rien d'inutile | une variable, constante, fonction ou procédure déclarée mais jamais utilisée est une erreur : le programme ne s'exécute pas |
| 🔗 Chaînes | il n'existe pas d'opérateur de concaténation ; pour afficher plusieurs valeurs : `Ecrire(a, b)` |
| 🌍 Erreurs | affichées en français et en anglais, le programme s'arrête à la **première** |

## 🧱 Structure d'un programme

```
Algorithme <nom>
    { fonctions et procédures }
    [ Variables ... ]
    [ Constantes ... ]
Debut
    instructions
Fin
```

- Un seul algorithme par fichier.
- Fonctions et procédures **avant** les déclarations, déclarations **avant** `Debut`.
- Les blocs `Variables` et `Constantes` peuvent venir dans n'importe quel ordre, chacun une seule fois.
- Pas de `:` après `Variables` ni `Constantes`.

## 🔢 Types

| Type | Exemple de valeur |
|---|---|
| `entier` | `42` |
| `reel` | `3.14` |
| `booleen` | `vrai`, `faux` |
| `chaine` | `"bonjour"` (guillemets doubles) |
| `caractere` | `'a'` (apostrophes) |
| `tableau` | voir plus bas |

Les pluriels sont acceptés (`entiers`, `reels`, `chaines`…).

## 📦 Déclarations

```
Variables
    X : entier
    A, B, C : reel
    Tableau T(5) : entier
    Tableau M(3, 3) : reel
    Tableau P(4, 5), Q(4, 5) : reel

Constantes
    PI ← 3.14
    MAX ← 100
    Tableau JOURS ← ("Lundi", "Mardi", "Mercredi")
```

| Règle | Détail |
|---|---|
| Plusieurs noms | `A, B, C : reel` déclare trois variables du même type |
| Tableaux | 1 ou 2 dimensions, la taille est donnée entre parenthèses |
| Tableau constant | liste de valeurs entre parenthèses, sans type ni dimension |
| Constante | `NOM ← expression`, le type vient de la valeur |
| Indices | les indices des tableaux commencent à **0** : `T(0)` est le premier élément |

## ⚙️ Fonctions et procédures

```
Fonction somme(TAB : Tableau entier, n : entier) : entier
Variables
    i, s : entier
Debut
    ...
    Retourne s
Fin

Procedure afficher(TAB : Tableau entier, n : entier)
Debut
    ...
Fin
```

| | Fonction | Procédure |
|---|---|---|
| Type de retour | **obligatoire** (`: type`) | **jamais** |
| Résultat | `Retourne <expression>` | aucun |
| Appel | dans une expression | comme une instruction : `afficher(T, 5)` |

- Paramètres séparés par des virgules : `nom : type`.
- Un paramètre tableau s'écrit `nom : Tableau type`.
- Une fonction peut retourner un tableau : `Fonction f(n : entier) : Tableau entier`.
- Une fonction et une procédure ont leurs propres `Variables` et `Constantes`, puis `Debut ... Fin`.

## 📝 Instructions

| Instruction | Forme |
|---|---|
| Affectation | `X ← 5`, `T(i) ← 10`, `M(i, j) ← 3.14` |
| Écrire | `Ecrire("x = ", x)` |
| Lire | `Lire(X)`, `Lire(X, Y)`, `Lire(N(i))` |
| Retourner | `Retourne <expression>` |
| Appel de procédure | `afficher(T, 5)` |

### 🔀 Si

```
Si <condition> Alors
    ...
Sinon
    ...
Fin si
```
`Sinon` est facultatif.

### 🧭 Cas

```
Cas n vaut
    1 : Ecrire("Lundi")
    2 : Ecrire("Mardi")
    Sinon : Ecrire("Erreur")
Fin cas
```

- `Sinon` est **obligatoire**.
- Une branche à une seule instruction s'écrit directement. À plusieurs instructions, il faut l'encadrer par `Debut ... Fin` :

```
Cas fruit vaut
    "pomme" :
        Debut
            Ecrire("Kilo 2200")
            Ecrire("Reduction 25%")
        Fin
    Sinon : Ecrire("Fruit inconnu")
Fin cas
```

### 🔁 Boucles

```
Pour i ← 1 a 10 pas 1 faire
    ...
Fin pour

Tant que <condition> faire
    ...
Fin tant que

Repeter
    ...
Jusqu'a <condition>
```

- `Pour` : le mot `pas` est **obligatoire** et le pas est un entier positif.
- `Repeter` n'a pas de `Fin repeter` : il se termine par `Jusqu'a <condition>`.

## 🧮 Expressions

### Opérateurs

| Famille | Opérateurs |
|---|---|
| Arithmétiques | `+` `-` `*` `/` `^` `div` `mod` |
| Comparaison | `=` `<` `>` `<=` `>=` `<>` |
| Logiques | `non` `et` `ou` |

### Priorités (de la plus forte à la plus faible)

| Niveau | Opérateurs | Associativité |
|---|---|---|
| 1 | `^` | droite → gauche |
| 2 | `-` unaire | droite → gauche |
| 3 | `*` `/` `div` `mod` | gauche → droite |
| 4 | `+` `-` | gauche → droite |
| 5 | `=` `<` `>` `<=` `>=` `<>` | non chaîné |
| 6 | `non` | droite → gauche |
| 7 | `et` | gauche → droite |
| 8 | `ou` | gauche → droite |

Exemples vérifiés : `-2^2` vaut `-4`, `2^3^2` vaut `512`, `a ou b et c` se lit `a ou (b et c)`.

### Éléments d'une expression

nombre, chaîne, caractère, booléen, nom de variable, appel de fonction `f(x, y)`, élément de tableau `T(i)` ou `M(i, j)`, parenthèses `( ... )`.

## 🧪 Exemple complet

```
Algorithme Maximum
Variables
    X, Y, Max : reel
Debut
    Ecrire("Entrez deux valeurs : ")
    Lire(X, Y)
    Max ← X
    Si Max < Y Alors
        Max ← Y
    Fin si
    Ecrire("Le maximum est : ", Max)
Fin
```

## 🚧 Erreurs fréquentes

| Message ou symptôme | Cause |
|---|---|
| « bloc 'variable' doit contenir au moins une déclaration » | `Variables:` avec deux-points, ou bloc vide |
| « pas : c'est ce qui était attendu » | `Pour` sans `pas` |
| « déclaré mais jamais utilisé » | variable inutilisée |
| `a <- 5` refusé | l'affectation s'écrit `←` ou `<--` |
| Bloc de commentaire jamais fermé | `%` d'ouverture sans `%` de fermeture |
