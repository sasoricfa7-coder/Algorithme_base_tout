# 🗺️ CARTE DU CODE ET DES TESTS

![carte](https://img.shields.io/badge/rep%C3%A8res-grep-blue) ![tests](https://img.shields.io/badge/tests-lance__test.py-green)

> Pour guider une modification : **fichier → méthode → repère (`grep`)**. Ce fichier dit où chercher.

## 🔍 Où modifier quoi

| Je veux… | 📁 Fichier | Méthode / repère |
|---|---|---|
| Ajouter un mot-clé, un opérateur, un synonyme | `EVANA/AVANT_TOUS/langage.json` | normalisation (voir `contexte.txt`) |
| Changer la lecture du texte / jetons | `EVANA/LEXER/` | `lexer_alpha_numerique.py`, `lexer_symboles.py`, `lexer_texte.py` |
| Syntaxe d'un paramètre / d'une fonction | `EVANA/PARSEUR/parse_structure.py` | `parse_aide_parametre`, `parse_fonction` |
| Syntaxe d'une déclaration (variables, tableau, liste) | `EVANA/PARSEUR/parse_declarations.py` | |
| Syntaxe si / pour / cas / tant que | `EVANA/PARSEUR/parse_controle.py` | |
| `et` / `ou` / `non` / comparaisons | `EVANA/PARSEUR/parse_logique.py` | |
| Nœuds de l'AST (dataclasses) | `EVANA/TYPES_CREER/__parseur.py` | `Parametre`, `Fonction`… (nouveaux champs **en dernier**, avec défaut) |
| Règles de types, messages sémantiques | `EVANA/SEMANTIQUE/semantique_*.py` | `visiter_fonctions`, `visiter_retourne`, `visiter_declarations` |
| Vérification d'un appel de native | `EVANA/SEMANTIQUE/semantique_expressions.py` | `verifier_appel_bibliotheque` |
| Symboles, portées, « inutilisé » | `EVANA/SEMANTIQUE/tables.py`, `symbole.py` | |
| Exécution d'une expression / d'un appel de fonction | `EVANA/INTERPRETEUR/interpreteur_expressions.py` | `evaluer_expression` |
| Exécution d'un appel de procédure | `EVANA/INTERPRETEUR/interpreteur_appels.py` | `executer_appel_instruction` |
| Copie des tableaux / listes à l'entrée | `EVANA/INTERPRETEUR/interpreteur_tableaux.py` | `copie_profonde` |
| Affichage des valeurs | `EVANA/INTERPRETEUR/interpreteur_base.py` | `formater`, `texte_valeur` |
| Ajouter une fonction native | `EVANA/TYPES_CREER/NATIFS/natifs_*.py` | `"nom": Native((types,), "retour", fonction)` |
| Moteurs externes (Python) | `EVANA/MOTEURS/` | `moteur_base.py`, `moteur_python.py` |
| Commandes `evana …` | `EVANA/AVANT_TOUS/avant_lexer.py` | |

> Pièges connus : le `Symbole` d'une liste a pour `type` le type **d'élément** (`"entier"`), `nature="liste"`, `nb_dimensions=1` ; le type d'**expression** est `"liste entier"`. L'interpréteur garde un dictionnaire plat `self.tout_type` : le sauvegarder/restaurer autour d'un appel (`anciens_types`).

## 🧪 Les tests (`lance_test.py`)

| Commande | Usage |
|---|---|
| `evana test` / `-f` | facile, ≈ 26 s : **chaque changement** |
| `evana test -n` | normal |
| `evana test -d` | difficile, ≈ 52 min : **chaque soir** |
| `--phase X` | une seule phase : `nominal`, `entrees`, `mutations`, `saisie`, `natifs`, `listes`, `moteurs`, `casse_moteurs`, `sans_moteur`, `aleatoire`… |

| Catégorie | Sens |
|---|---|
| 🔴 `CRASH_PYTHON*`, `*_NON_RESPECTE`, `SUSPECT`, `MAUVAIS_RESULTAT`, `TIMEOUT`, `LISTES_DIFFERENTIEL`, `LISTES_STRESS` | **bloquent** : à corriger |
| 🟡 `*_A_DECIDER` | décision à prendre (ne bloque pas) |
| 🔵 `LENT_(info)` | information |
| 🟠 `LISTES_MESSAGE_FR_SEUL` | message sans partie anglaise |

**Exos** : `.TEST/<dossier>/exoN.algo` (+ `.in` = une saisie par ligne) ; l'oracle Python `.TEST/refs/exoN.py` définit `ref(entrees) -> lignes attendues`. Dossiers : `8_listes` (70–83), `9_natifs` (84–93), `10_listes_parametres` (94–103).

### Ajouter un test
1. Exo : créer `exoN.algo` (+ `.in`) dans le bon dossier et `refs/exoN.py`.
2. Cas de liste : tuple `(nom, code, attendu, {options})` dans `CAS_LISTES_*` ; `attendu` = liste de lignes, ou `"ERREUR"` / `"ERREUR@Analyseur_semantique"`.
3. Natives : ligne dans `_NATIFS_TOUS` (les cas arité/types/valeur jetée sont générés).
4. Toujours vérifier qu'un test **échoue** quand on casse volontairement la fonctionnalité.

### 🧹 Déplacement de `lance_test.py` vers `.SCRIPT/` (à finir)
Deux chemins pointent encore vers la racine :
- `.SCRIPT/lance_test.py` : `RACINE = os.path.dirname(os.path.abspath(__file__))` doit devenir `RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))`.
- `EVANA/AVANT_TOUS/avant_lexer.py` (commande `evana test`) : `script_test = Path(__file__).resolve().parent.parent.parent / "lance_test.py"` doit pointer vers `... / ".SCRIPT" / "lance_test.py"`.

## 🆕 Checklist « nouvelle fonctionnalité »
- [ ] Parseur (+ champ AST en dernier, défaut)  - [ ] Sémantique (types + messages FR // EN)
- [ ] Interpréteur  - [ ] 2–3 exos + oracle  - [ ] cas d'erreur `ERREUR@…`
- [ ] `-f` vert  - [ ] casser exprès pour vérifier les tests  - [ ] journal dans `01_ETAT_ET_A_FAIRE.md`
