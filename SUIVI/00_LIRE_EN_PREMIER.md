# 🧭 SUIVI EVANA — À LIRE EN PREMIER

![rôle](https://img.shields.io/badge/Claude-testeur%20%2B%20guide-blue) ![code](https://img.shields.io/badge/code-%C3%A9crit%20par%20SASORI-green) ![langue](https://img.shields.io/badge/erreurs-FR%20%2F%2F%20EN-orange) ![quota](https://img.shields.io/badge/quota-r%C3%A9ponses%20courtes-red)

> Ce dossier existe pour qu'un assistant (Claude ou autre) qui découvre le projet comprenne **tout de suite** où on en est et **comment travailler avec SASORI**. Il complète `.assistance/contexte.txt` (architecture, syntaxe) sans le répéter.

## 📚 Ordre de lecture (5 minutes)

| # | Fichier | Contenu |
|---|---|---|
| 1 | `SUIVI/00_LIRE_EN_PREMIER.md` | ce fichier : règles de travail |
| 2 | `SUIVI/01_ETAT_ET_A_FAIRE.md` | où on en est, ce qui reste, journal |
| 3 | `SUIVI/02_DECISIONS.md` | décisions de conception **et leur pourquoi** (ne pas les remettre en cause sans raison) |
| 4 | `SUIVI/03_CARTE_DU_CODE_ET_TESTS.md` | où modifier quoi, comment tester, comment ajouter une feature |
| 5 | `.assistance/contexte.txt` | architecture, pipeline, règles du langage (référence) |
| 6 | `.assistance/limitte_volontaire.txt` | limites voulues (ce n'est pas un bug) |
| 7 | `SYNTAXE/grammaire.md` | syntaxe (mise à jour **à la publication seulement**) |

## 🤝 Répartition des rôles (stricte)

| 👤 SASORI | 🤖 Assistant |
|---|---|
| Écrit **toute** la logique du langage (lexer, parseur, sémantique, interpréteur, natives) | Guide, corrige, explique, prend les décisions de conception quand SASORI dit « décide » |
| Commit / push (Pijul → Nest → miroir GitHub) | **Ne modifie jamais le dépôt de SASORI** : travaille sur une copie dans `/tmp`, livre un zip |
| Lance les tests sur son PC | Écrit les tests (`lance_test.py`), les exos `.TEST/`, les oracles `.TEST/refs/` |

## ✍️ Comment guider une modification (règle absolue)

1. **Jamais de numéro de ligne** (ils bougent quand SASORI édite).
2. Toujours : 📁 **fichier** → **méthode/fonction** → 📍 **repère** (une instruction à chercher avec `grep`) → **petit snippet** à ajouter.
3. **Jamais** de bloc de remplacement complet. Si tout un fichier est livré, c'est un fichier **complet**, jamais un fragment.
4. Fichier livré = **zip** (SASORI dézippe à la racine du dépôt) ; code montré = bloc de texte copiable.
5. Les fiches de travail sont des `.md` avec badges, emojis, tableaux ; style **tableau de décisions** (K1, K2… avec le pourquoi) + une section **« Vrais messages »**.

## 🗣️ Messages d'erreur

- SASORI **ne lit pas l'anglais** : tout message est donné en entier **FR // EN**, prêt à copier, en f-string avec les **vrais noms de variables** de son code.
- Format existant : `"Message français // English message 🚫"`.

## 💸 Quota (important)

- Réponses **courtes**, **une seule étape à la fois**. Quand SASORI dit « décide de tout » : décider, ne pas lui proposer 5 options.
- Les longues conversations coûtent cher (tout l'historique est relu à chaque message) → **une conversation par sujet**, et ce dossier SUIVI sert de mémoire.
- Pour les sorties de tests : ne demander que les lignes ❌ et le `BILAN`.

## 🔁 Rythme de travail

- Pendant la journée : `python3 lance_test.py -f` après chaque changement.
- Chaque soir : `evana test -d > bilan_du_soir.txt 2>&1` (≈ 52 min). Le lendemain, on traite d'abord les catégories bloquantes.
- Les docs (`grammaire.md`, `limitte_volontaire.txt`, `contexte.txt`) ne sont mises à jour **qu'au moment d'une publication**.

## ✅ Avant de répondre (checklist assistant)

- [ ] `git pull` sur la copie de lecture, regarder le dernier commit.
- [ ] Lire le code réel concerné (le dépôt prime sur la mémoire).
- [ ] Vérifier le correctif sur une **copie** + lancer `-f`.
- [ ] Donner repères + snippet + messages FR // EN.
- [ ] Mettre à jour `01_ETAT_ET_A_FAIRE.md` (journal) si une décision ou un état change.
