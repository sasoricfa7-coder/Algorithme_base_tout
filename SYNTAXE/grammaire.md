# 📖 Syntaxe d'EVANA

![Version](https://img.shields.io/badge/EVANA-0.0.0--PreAlpha-0A7BFF)
![Langue](https://img.shields.io/badge/langue-fran%C3%A7ais-081E44)
![Casse](https://img.shields.io/badge/casse%20et%20accents-ignor%C3%A9s-CADCEE?labelColor=081E44)

Ce document décrit ce que le langage accepte aujourd'hui. Il est vérifié contre l'interpréteur.

## 🔤 Conventions générales

| Règle | Détail |
|---|---|
| ✍️ Casse et accents | ignorés : `Debut`, `DEBUT`, `début` sont identiques |
| 🔌 Noms de moteur | seule exception : les noms venant d'un moteur externe respectent la casse (`Math` n'existe pas, `math` existe) |
| 📏 Une instruction par ligne | deux instructions sur la même ligne sont une erreur |
| 💬 Commentaires | `%` ... `%` (bloc, même sur plusieurs lignes) ou `#` jusqu'à la fin de la ligne ; un `%` à l'intérieur d'un bloc s'écrit `\%` |
| ➡️ Affectation | `←`, ou `<--` au clavier (jamais `<-`) |
| 🚫 Chaînage interdit | `a < b < c` et `a ← b ← c` sont refusés |
| 🧹 Rien d'inutile | une variable, constante, fonction ou procédure déclarée mais jamais utilisée est une erreur : le programme ne s'exécute pas |
| 🔗 Chaînes | il n'existe pas d'opérateur de concaténation ; pour afficher plusieurs valeurs : `Ecrire(a, b)` |
| 🌍 Erreurs | affichées en français et en anglais, le programme s'arrête à la **première** |
| ⛔ Point-virgule | `;` n'est pas géré : une erreur « Terme non pris en charge » |

## 🧱 Structure d'un programme

```
Algorithme <nom>
    { lignes de moteur }
    { fonctions et procédures }
    [ Variables ... ]
    [ Constantes ... ]
Debut
    instructions
Fin
```

- Un seul algorithme par fichier.
- Les lignes de moteur viennent **directement** après `Algorithme` (voir « Moteurs externes »).
- Fonctions et procédures **avant** les déclarations, déclarations **avant** `Debut`.
- Les blocs `Variables` et `Constantes` peuvent venir dans n'importe quel ordre, chacun une seule fois.
- Pas de `:` après `Variables` ni `Constantes`.
- Un bloc `Variables` ou `Constantes` ne peut pas être vide.
- Le nom de l'algorithme est unique dans tout le programme : aucune donnée globale, fonction ou procédure ne peut le porter.

### Mots équivalents

Le vocabulaire accepte des variantes, normalisées en interne :

| Écrit | Équivalent |
|---|---|
| `<--` | `←` |
| `retourner` | `retourne` |
| `jusqua`, `jusqu'à` | `jusqu'a` |
| pluriels : `entiers`, `reels`, `chaines`, `booleens`, `caracteres`, `tableaux`, `variables`, `constantes`, `algorithmes` | singulier |
| `bool` | `booleen` |
| `chaine de caractères` (et variantes) | `chaine` |
| `fin fonction`, `fin procedure` | `fin` |

## 🔢 Types

| Type | Exemple de valeur |
|---|---|
| `entier` | `42` |
| `reel` | `3.14` (séparateur décimal : le point) |
| `booleen` | `vrai`, `faux` |
| `chaine` | `"bonjour"` (guillemets doubles) |
| `caractere` | `'a'` (apostrophes) ; `"a"` (chaîne d'un seul caractère) est aussi accepté |
| `tableau` | voir plus bas |

Un `entier` est accepté partout où un `reel` est attendu (promotion automatique). L'inverse est refusé : `x ← 5.5` avec `x : entier` est une erreur.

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
| Taille | chaque dimension doit être supérieure à 1 (pour une seule case, utilisez une variable simple) |
| Mélange interdit | tableaux 1D et 2D, ou tableaux et variables, sur la même ligne |
| Tableau constant | liste d'**au moins deux** valeurs entre parenthèses, sans type ni dimension ; 1D seulement |
| Constante | `NOM ← expression`, le type vient de la valeur ; elle ne peut pas être modifiée |
| Indices | les indices des tableaux commencent à **0** : `T(0)` est le premier élément ; hors limites = erreur |
| Initialisation | pas d'initialisation directe d'une variable : on l'affecte dans le corps |
| Point dans un nom | interdit pour une donnée (`x.y`) : le point est réservé aux noms de module |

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
- Un paramètre tableau s'écrit `nom : Tableau type` (1 dimension). Il est **copié** à l'entrée de la fonction.
- Une fonction peut retourner un tableau : `Fonction f(n : entier) : Tableau entier`.
- Une fonction et une procédure ont leurs propres `Variables` et `Constantes`, puis `Debut ... Fin`.
- Les variables d'une fonction sont locales : deux fonctions peuvent utiliser le même nom.
- La récursivité (y compris mutuelle) est permise.
- Un argument `entier` est accepté pour un paramètre `reel`.

## 📝 Instructions

| Instruction | Forme |
|---|---|
| Affectation | `X ← 5`, `T(i) ← 10`, `M(i, j) ← 3.14` |
| Écrire | `Ecrire("x = ", x)` : les valeurs sont séparées par une espace, puis retour à la ligne |
| Lire | `Lire(X)`, `Lire(X, Y)`, `Lire(N(i))` : la saisie doit correspondre au type, sinon erreur claire |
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
`Sinon` est facultatif. Une condition doit être un booléen. Comparer deux expressions identiques (`x = x`) est refusé (tautologie).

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

- `Pour` : le mot `pas` est **obligatoire** ; le pas est un entier non nul, négatif pour compter à rebours : `Pour i ← 3 a 1 pas -1 faire`. Une boucle qui ne peut jamais s'exécuter avec des bornes constantes (`Pour i ← 5 a 1 pas 1`) est une erreur.
- Le mot `a` (ou `à`) entre les bornes n'est pas un mot réservé : `a` reste utilisable comme nom de variable ailleurs.
- Les bornes et le pas sont des entiers.
- `Repeter` n'a pas de `Fin repeter` : il se termine par `Jusqu'a <condition>`.

## 🧮 Expressions

### Opérateurs

| Famille | Opérateurs |
|---|---|
| Arithmétiques | `+` `-` `*` `/` `^` `div` `mod` |
| Comparaison | `=` `<` `>` `<=` `>=` `<>` |
| Logiques | `non` `et` `ou` |

| Opérateur | Règle |
|---|---|
| `/` | donne toujours un `reel` (`7 / 2` vaut `3.5`) |
| `div`, `mod` | division entière : le quotient est tronqué **vers zéro** (`-5 div 2` vaut `-2`, `-5 mod 3` vaut `-2`, `5 mod -3` vaut `2`) |
| `^` | `2 ^ -1` vaut `0.5` ; `0 ^ -1`, racine d'un négatif ou résultat démesuré sont des erreurs |
| `/`, `div`, `mod` par zéro | erreur (à la compilation si le zéro est écrit, sinon à l'exécution) |
| `< > <= >=` | deux nombres ou deux textes, jamais des booléens |
| `et`, `ou`, `non` | uniquement sur des booléens |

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

## 🧰 Fonctions intégrées

| Fonction | Effet | Exemple |
|---|---|---|
| `racine(x)` ou `sqrt(x)` | racine carrée, toujours un `reel` | `racine(16)` vaut `4.0` |
| `entier(x)` | convertit un `reel` ou une `chaine` en entier (le réel est tronqué) | `entier(2.5)` vaut `2` |
| `reel(x)` | convertit un `entier` ou une `chaine` en réel | `reel("3.5")` vaut `3.5` |
| `chaine(x)` | convertit un nombre ou un booléen en texte | `chaine(42)` vaut `"42"` |

- Une conversion inutile est une erreur : `entier(3)`, `reel(2.5)`, `chaine("a")`.
- `racine` et `sqrt` sont réservés : aucun nom de donnée ne peut les porter.

## 🔤 Textes : interpolation, échappements, fin de ligne

| Écriture | Effet |
|---|---|
| `"Bonjour $nom"` | insère la valeur de la variable (casse ignorée) |
| `"${a + b}"` | insère le résultat d'une expression |
| `"$T(3)"`, `"$M(1, 2)"` | insère un élément de tableau |
| `\n`  `\t`  `\\`  `\"`  `\$`  `\%` | retour à la ligne, tabulation, `\`, `"`, `$`, `%` |
| `Ecrire("a", fin("!"))` | remplace le retour à la ligne final par `!` (`fin("")` pour aucun) |

- Un échappement inconnu (`\x`) est une erreur.
- `fin(...)` prend une chaîne ou un caractère, jamais un nombre.

## 🖨️ Affichage des valeurs

| Valeur | Affichage |
|---|---|
| Entier | groupé par milliers avec `_` : `1_000_000` |
| Réel | 12 chiffres significatifs, jamais de notation scientifique, jamais de `nan`, `inf` ni `-0.0` : `1/3` donne `0.333333333333`, `100.0` reste `100.0` |
| Booléen | `VRAI`, `FAUX` |

Un entier de plus de 4300 chiffres ne peut pas être affiché (erreur claire).

## 🔌 Moteurs externes (Python)

Un moteur donne accès aux fonctions d'un langage externe. Les lignes de moteur se placent
directement après `Algorithme`, avant les fonctions et les procédures.

### Deux formes

```
Python: inclure math
Python: depuis math inclure sqrt alias rac, cos alias cosinus, pi
```

- `inclure <module>` : tous les noms publics du module, écrits tels quels (`cos(0)`, `pi`).
- `depuis <module> inclure <nom> [alias <autre nom>], ...` : seulement les noms listés. La liste peut
  continuer à la ligne après une virgule.
- Un module avec un point se note entier : `Python: depuis os.path inclure join`.
- L'appel qualifié `math.cos(0)` n'existe pas : après `inclure math`, on écrit `cos(0)`.
- Aucun type dans une ligne de moteur.

### Règles

- **Collision = erreur** : un nom de moteur ne peut pas être aussi le nom d'une variable globale, d'une
  fonction, d'une procédure ou de l'algorithme. Une variable locale ou un paramètre du même nom est permis.
- **Règle Go** : un nom importé et jamais utilisé est une erreur. Pour `inclure <module>`, c'est
  une erreur si aucun nom du module n'est utilisé.
- **Noms réservés** : un nom Python qui est un mot réservé d'EVANA (`mod`) demande un alias
  (`mod alias reste`). `racine` et `sqrt` sont natifs : `depuis math inclure sqrt` est inutile,
  `sqrt alias rac` donne la racine de Python sous un autre nom.
- **Constantes** (`pi`, `e`…) : lecture seule.
- **Casse** : les mots d'EVANA ne dépendent pas de la casse. Les noms du moteur, si : `Math` n'existe pas, `math` existe.
- **Nom ambigu** (`calendar` et `Calendar` dans le module `calendar`) : erreur seulement quand on
  l'utilise ; on le désambiguïse avec `depuis calendar inclure Calendar alias cal`.

### Valeurs

Une valeur n'entre dans EVANA que si c'est un entier, un réel, un booléen ou une chaîne.
`None`, `nan`, `inf` et les objets sont refusés. Un appel de moteur comme instruction peut renvoyer
n'importe quoi (il est ignoré). Les erreurs du moteur s'affichent telles quelles, avec la ligne.
Les opérateurs sont contrôlés à l'exécution sur les valeurs de moteur (`"a" + 1` est une erreur claire).

### Interdire les moteurs

`evana programme.algo sans_moteur` refuse toute ligne de moteur avant d'importer quoi que ce soit.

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
| « Terme non pris en charge : ';' » | point-virgule en fin de ligne |
| « Les dimensions du tableau … doivent être > 1 » | tableau d'une seule case |
| « Le Sinon est obligatoire dans Cas » | `Cas` sans `Sinon` |
| « Le module 'x' est inclus mais aucun de ses noms n'est utilisé » | `Python: inclure x` jamais exploité ; utiliser un nom ou retirer la ligne |
| « Le nom 'e' est déjà pris par le module 'math' » | donnée globale ou fonction du même nom qu'un nom de moteur ; renommer ou importer avec `depuis` |
| « 'x' est ambigu dans le module … » | deux noms ne différant que par la casse (`calendar`, `Calendar`) ; `depuis … inclure <nom exact> alias <autre>` |
| « 'sqrt' est déjà natif dans EVANA » | `depuis math inclure sqrt` est inutile |
| « Les lignes de moteur sont interdites avec sans_moteur » | le programme est lancé avec l'option `sans_moteur` |
| « Le moteur a renvoyé … : valeur interdite » | le moteur renvoie `None`, `nan`, `inf` ou un objet |
