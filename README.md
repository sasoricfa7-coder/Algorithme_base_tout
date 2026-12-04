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

EVANA est un langage de pseudo-code algorithmique en français : on écrit un algorithme dans un fichier `.algo`, et EVANA l'exécute. Les erreurs sont expliquées en français et en anglais.

> 🚧 **0.0.0-PreAlpha** : premier jalon. Tout s'exécute, rien de nouveau n'existe encore. Le numéro dit où on en est, pas où on va.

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
| `evana version` (ou `-v`) | affiche la version |
| `evana test` | lance tous les tests de l'interpréteur |
| `evana aide` (ou `-h`) | liste les commandes |

Premier programme : `evana helloWorld.algo` affiche `Hello world`. La syntaxe complète est décrite dans [`SYNTAXE/grammaire.md`](SYNTAXE/grammaire.md).

## 🧪 Tests

`evana test` exécute plus de 60 exercices avec des centaines d'entrées volontairement hostiles (valeurs extrêmes, saisies absurdes, fin de fichier) et signale les plantages Python, les blocages et les résultats suspects.

## 🏗️ Architecture

Un programme traverse quatre étapes :

`code .algo` → **lexer** → **parseur** → **analyseur sémantique** → **interpréteur**

| Dossier | Rôle |
|---|---|
| `EVANA/AVANT_TOUS` | ligne de commande (`evana …`) |
| `EVANA/LEXER` | découpe le texte en jetons |
| `EVANA/PARSEUR` | construit l'arbre du programme |
| `EVANA/SEMANTIQUE` | vérifie les types et les déclarations |
| `EVANA/INTERPRETEUR` | exécute le programme |
| `EVANA/TYPES_CREER`, `EVANA/UTILS` | types partagés, erreurs, outils |
| `SYNTAXE` | grammaire du langage |
| `.TEST` et `lance_test.py` | exercices et banc d'essai |
| `INSTALLATEUR` | installateur multi-plateforme (Rust) |

## 📜 Licence

[GNU AGPLv3](LICENSE).
