![EVANA](LOGO/evana.png)

<div align="center">

# 🐴 EVANA

**Le pseudo-code algorithmique, en français, qui s'exécute.**

![Version](https://img.shields.io/badge/version-0.0.0--PreAlpha-0A7BFF)
![Licence](https://img.shields.io/badge/licence-AGPLv3-081E44)
![Python](https://img.shields.io/badge/Python-%E2%89%A5%203.10-CADCEE?labelColor=081E44)
![Systèmes](https://img.shields.io/badge/Linux%20%C2%B7%20Windows%20%C2%B7%20macOS-0A7BFF)

</div>

## ✨ Présentation

EVANA est un langage de pseudo-code algorithmique en français : on écrit un algorithme dans un fichier `.algo`, et EVANA l'exécute. Les erreurs sont expliquées en français et en anglais, avec le numéro de ligne.

> 🚧 **0.0.0-PreAlpha** : premier jalon publié. Il exécute tout le pseudo-code de référence, sans rien y ajouter.
> 🔌 **0.1.0 en préparation** : les *moteurs externes* (appeler les fonctions de Python depuis un algorithme).

## 📦 Installation

| Méthode | Pour qui | Comment |
|---|---|---|
| 🧰 Installateur | tout le monde | Télécharger l'installateur de votre système dans la page **Releases**, puis l'ouvrir. Python est inclus, aucune connexion n'est nécessaire, aucun droit administrateur. |
| 🧑‍💻 Depuis les sources | développeurs | Cloner le dépôt et utiliser Python 3.10 ou plus : `python3 EVANA/main.py helloWorld.algo` |

| Système | État |
|---|---|
| 🐧 Linux | testé |
| 🪟 Windows | compilé, pas encore testé sur machine réelle |
| 🍎 macOS | compilé, pas encore testé sur machine réelle |

Les installateurs ne sont pas signés : Windows (SmartScreen) et macOS (Gatekeeper) affichent un avertissement à la première ouverture.

## ▶️ Utilisation

| Commande | Effet |
|---|---|
| `evana fichier.algo` | exécute un programme |
| `evana fichier.algo ast` | affiche l'arbre du programme, sans l'exécuter |
| `evana fichier.algo token` | affiche les jetons, sans exécuter |
| `evana fichier.algo sans_moteur` | refuse toute ligne de moteur externe (voir plus bas) |
| `evana version` | affiche la version |
| `evana test` | lance les tests (mode facile) ; `evana test -n` normal, `evana test -d` difficile |
| `evana aide` | liste les commandes |

Premier programme : `evana helloWorld.algo` affiche `Hello world`. La syntaxe complète est décrite dans [`SYNTAXE/grammaire.md`](SYNTAXE/grammaire.md).

## 🔌 Moteurs externes

Un programme peut appeler les fonctions d'un langage externe (aujourd'hui : Python), juste après `Algorithme` :

```
Algorithme exemple
Python: depuis math inclure sqrt alias rac, pi
Debut
    Ecrire(rac(16), pi)
Fin
```

| Ce que ça permet | Ce que ça garantit |
|---|---|
| Hasard, mathématiques, dessin (`turtle`), système… | Les erreurs du moteur s'affichent telles quelles, avec la ligne |
| Un nom en collision avec le vôtre est une erreur | Une valeur n'entre dans EVANA que si c'est un entier, un réel, un booléen ou une chaîne |

⚠️ Un moteur exécute du vrai code Python (`os.system` peut lancer n'importe quelle commande). Pour exécuter un programme dont vous n'êtes pas l'auteur : `evana fichier.algo sans_moteur`.

Des exemples complets sont dans [`.TEST/JEU`](.TEST/JEU) : un jeu de déduction (`code_secret.algo`) et un dessin animé qui écrit votre prénom en néon (`signature.algo`, demande `python3-tk`).

## 🧪 Tests

`evana test` lance le banc d'essai, en trois niveaux :

| Mode | Contenu |
|---|---|
| `evana test` (facile) | les 68 exercices nominaux, les programmes de `.TEST/MOTEUR` et l'option `sans_moteur` |
| `evana test -n` (normal) | + des centaines d'entrées volontairement hostiles, les cas métier et 95 cas piégés de moteurs |
| `evana test -d` (difficile) | + mutations du code, limites, sécurité, programmes aléatoires |

Il signale les plantages Python, les blocages et les résultats suspects. Les résultats attendus des programmes de moteur sont dans `.TEST/MOTEUR/PYTHON/ATTENDU.txt`.

## 🏗️ Architecture

Un programme traverse quatre étapes :

`code .algo` → **lexer** → **parseur** → **analyseur sémantique** → **interpréteur**

| Dossier | Rôle |
|---|---|
| `EVANA/AVANT_TOUS` | ligne de commande (`evana …`) et vocabulaire du langage (`langage.json`) |
| `EVANA/LEXER` | découpe le texte en jetons |
| `EVANA/PARSEUR` | construit l'arbre du programme |
| `EVANA/SEMANTIQUE` | vérifie les types et les déclarations |
| `EVANA/INTERPRETEUR` | exécute le programme |
| `EVANA/MOTEURS` | pont vers les moteurs externes (Python) |
| `EVANA/TYPES_CREER`, `EVANA/UTILS` | types partagés, erreurs, outils |
| `SYNTAXE` | grammaire du langage |
| `.TEST` et `lance_test.py` | exercices, programmes de moteurs, jeux d'exemple et banc d'essai |
| `INSTALLATEUR` | installateur multi-plateforme (Rust) |

## 📜 Licence

[GNU AGPLv3](LICENSE).
