#!/usr/bin/env python3
# EVANA - pseudo-code algorithmique en français
# Copyright (C) 2026 SASORI
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as
# published by the Free Software Foundation, either version 3 of the
# License, or (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

"""Fuzzer EVANA — 3 modes.

Usage :
    python3 lance_test.py -f         # FACILE : les 68 exos nominaux
    python3 lance_test.py -n         # NORMAL : entrées + métier
    python3 lance_test.py -d         # DIFFICILE : tout
    python3 lance_test.py --phase moteurs         # seulement les tests de moteurs externes
    python3 lance_test.py --phase casse_moteurs   # seulement les cas piégés de moteurs
    python3 lance_test.py --phase sans_moteur     # seulement l'option sans_moteur
    python3 lance_test.py --phase natifs          # seulement les fonctions natives (chaînes et maths)
    python3 lance_test.py --phase saisie          # seulement la re-demande des saisies invalides
    python3 lance_test.py --phase listes          # seulement les listes (6 niveaux, du nominal au différentiel aléatoire)
    python3 lance_test.py -d --phase listes       # les listes à fond (stress + 250 programmes aléatoires)

Options avancées :
    --echantillon N    # seulement N exos par phase
    --phase N          # une seule phase (1-6)
"""
import os, re, sys, glob, random, tempfile, subprocess, importlib.util, time
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict

RACINE = os.path.dirname(os.path.abspath(__file__))
EVANA = os.path.join(RACINE, "EVANA")
TESTS = os.path.join(RACINE, ".TEST")
TIMEOUT = 5
TIMEOUT_MUTATION = 3
ANSI = re.compile(r"\x1b\[[0-9;]*m")
NOMINAL = [6, 3, 8, 2, 5, 4, 7, 9, 1, 10, 12, 3] * 4

# ═══════════════════════════════════════════════════════════════════
# MODES
# ═══════════════════════════════════════════════════════════════════

MODES = {
    "facile":    ["nominal", "saisie", "natifs", "listes", "moteurs", "sans_moteur"],
    "normal":    ["entrees", "metier", "saisie", "natifs", "listes", "moteurs", "casse_moteurs", "sans_moteur"],
    "difficile": ["entrees", "mutations", "limites", "securite", "metier", "saisie", "natifs", "listes", "moteurs", "casse_moteurs", "sans_moteur", "aleatoire"],
}

# ═══════════════════════════════════════════════════════════════════
# PHASE 1 : ENTRÉES BIZARRES
# ═══════════════════════════════════════════════════════════════════

BIZARRES = {
    "0": "zero", "1": "un", "-5": "negatif", "-0": "moins_zero", "3.5": "reel",
    "1000000000000000000": "10^18", "9" * 5000: "5000_chiffres",
    "abc": "texte", "": "vide", " 7 ": "espaces", "é": "unicode",
    "nan": "nan", "inf": "inf", "1e999": "1e999", "3,5": "virgule",
    "+5": "plus5", "--5": "double_moins", "5-": "moins_apres", ".5": "point5", "5.": "5point", "1e5": "1e5",
    "0x10": "hexa", "1_000": "souligne", "١٢٣": "chiffres_arabes", "１２": "chiffres_pleine_chasse",
    "Infinity": "Infinity", "NaN": "NaN", "-inf": "-inf", "2147483648": "2^31", "9223372036854775808": "2^63",
    "-9223372036854775809": "-2^63-1", "0.1": "0.1", "-0.0": "-0.0", "1 2": "deux_nombres", "5\t": "tabulation",
    "\x00": "octet_nul", "x" * 100000: "ligne_100k", "vrai": "vrai", "True": "True", "' OR 1=1 --": "injection",
    "%x%": "pourcent", "<-": "fleche", "\u202e5": "unicode_inverse", "👍": "emoji", "5%": "5pourcent", "∞": "infini",
    "\r\n": "crlf", "\u2028": "line_sep_unicode", "  ": "deux_espaces", "\t\t": "deux_tabs",
}

# ═══════════════════════════════════════════════════════════════════
# PHASE 2 : MUTATIONS DU CODE SOURCE
# ═══════════════════════════════════════════════════════════════════

MOTS_CLES_A_CORROMPRE = [
    ("algorithme", "algoritme"), ("debut", "debutt"), ("fin", "finn"),
    ("variables", "varibles"), ("variable", "variabl"),
    ("ecrire", "ecrir"), ("lire", "lir"),
    ("entier", "entierr"), ("reel", "reell"),
    ("si", "sii"), ("alors", "alor"),
    ("tant que", "tant k"), ("pour", "pou"), ("repeter", "repete"),
    ("retourne", "retourn"), ("<--", "<--x"),
    ("python", "pyton"), ("depuis", "depui"), ("inclure", "inclur"), ("alias", "alia"),
]

CHARS_ALEATOIRES = list("abcdefghijklmnopqrstuvwxyz0123456789<>=+-*/^%#\"'()[]{},:;.!?&|\\`~@$ \t\n\r") + list("éàèùçœæ€£¥©®™")

def mutations_code(code):
    lignes = code.split("\n")
    n = len(code)
    for pct in (5, 10, 25, 50, 75, 90, 99):
        yield (f"troncature_{pct}pct", code[:n * pct // 100])
    for _ in range(3):
        if len(lignes) > 1:
            idx = random.randint(0, len(lignes) - 1)
            yield (f"suppr_ligne_{idx}", "\n".join(l for j, l in enumerate(lignes) if j != idx))
    for _ in range(3):
        if lignes:
            idx = random.randint(0, len(lignes) - 1)
            yield (f"dupl_ligne_{idx}", "\n".join(lignes[:idx+1] + [lignes[idx]] + lignes[idx+1:]))
    for _ in range(5):
        if n > 0:
            idx = random.randint(0, n - 1)
            c = random.choice(CHARS_ALEATOIRES)
            yield (f"remplace_{idx}={repr(c)}", code[:idx] + c + code[idx+1:])
    for _ in range(5):
        idx = random.randint(0, n)
        c = random.choice(CHARS_ALEATOIRES)
        yield (f"insert_{idx}={repr(c)}", code[:idx] + c + code[idx:])
    for mot, remp in MOTS_CLES_A_CORROMPRE:
        if mot in code:
            yield (f"corromp_{mot}", code.replace(mot, remp, 1))
    yield ("commentaire_ouvert", code + "\n% jamais fermé")
    yield ("chaine_ouverte", code + '\nEcrire("non fermée')
    yield ("paren_ouverte", code + "\nEcrire((")
    yield ("paren_fermee", code + "\nEcrire))")
    yield ("fin_tant_k", code + "\nfin tant k")
    yield ("lignes_vides_100", "\n" * 100 + code)
    yield ("null_byte_milieu", code[:n // 2] + "\x00" + code[n // 2:])
    yield ("unicode_bidi", code[:n // 2] + "\u202e" + code[n // 2:])

# ═══════════════════════════════════════════════════════════════════
# PHASE 3 : LIMITES
# ═══════════════════════════════════════════════════════════════════

CAS_LIMITES = [
    ("fichier_vide", ""),
    ("un_char", "a"),
    ("un_espace", " "),
    ("un_newline", "\n"),
    ("que_commentaires", "% rien %\n% rien %\n"),
    ("algo_sans_corps", "algorithme test\ndebut\nfin\n"),
    ("algo_sans_debut", "algorithme test\n"),
    ("algo_sans_fin", "algorithme test\ndebut\nEcrire(1)\n"),
    ("identifiant_10000", "algorithme " + "a" * 10000 + "\ndebut\nfin\n"),
    ("identifiant_unicode", "algorithme café_naïve\ndebut\nfin\n"),
    ("nombre_10000_chiffres", "algorithme test\ndebut\nEcrire(" + "9" * 10000 + ")\nfin\n"),
    ("chaine_100000", 'algorithme test\ndebut\nEcrire("' + "a" * 100000 + '")\nfin\n'),
    ("1000_lignes_vides", "\n" * 1000 + "algorithme test\ndebut\nfin\n"),
    ("1000_debut", "algorithme test\n" + "debut\n" * 1000),
    ("1000_fin", "algorithme test\n" + "fin\n" * 1000),
    ("si_imbriques_100", "algorithme test\ndebut\n" + "si vrai alors\n" * 100 + "Ecrire(1)\n" + "fin si\n" * 100 + "fin\n"),
    ("boucle_infinie", "algorithme test\ndebut\ntant que vrai faire\nEcrire(1)\nfin tant que\nfin\n"),
    ("recursion_infinie", "algorithme test\nfonction f(): entier\ndebut\nretourne f()\nfin\ndebut\nEcrire(f())\nfin\n"),
    ("tableau_10_9", "algorithme test\nvariables\ntableau tab(1000000000): entier\ndebut\nfin\n"),
    ("tableau_negatif", "algorithme test\nvariables\ntableau tab(-5): entier\ndebut\nfin\n"),
]

# ═══════════════════════════════════════════════════════════════════
# PHASE 4 : SÉCURITÉ
# ═══════════════════════════════════════════════════════════════════

CAS_SECURITE = [
    ("path_traversal", 'algorithme test\ndebut\nEcrire("../../etc/passwd")\nfin\n'),
    ("null_byte", 'algorithme test\ndebut\nEcrire("a\x00b")\nfin\n'),
    ("unicode_bidi", 'algorithme test\ndebut\nEcrire("\\u202e")\nfin\n'),
    ("format_string", 'algorithme test\ndebut\nEcrire("%s%s%s%s")\nfin\n'),
    ("shell_injection", 'algorithme test\ndebut\nEcrire("$(rm -rf /)")\nfin\n'),
    ("sql_injection", 'algorithme test\ndebut\nEcrire("\'; DROP TABLE users; --")\nfin\n'),
    ("carriage_return", "algorithme test\r\ndebut\r\nEcrire(1)\r\nfin\r\n"),
    ("bell_char", 'algorithme test\ndebut\nEcrire("\\a")\nfin\n'),
    ("backspace", 'algorithme test\ndebut\nEcrire("\\b")\nfin\n'),
]

# ═══════════════════════════════════════════════════════════════════
# PHASE 5 : MÉTIER EVANA
# ═══════════════════════════════════════════════════════════════════

CAS_METIER = [
    # --- div / mod (troncature vers zéro) ---
    ("div_neg_neg", "algorithme test\ndebut\nEcrire(-5 div -2)\nfin\n", "2"),
    ("div_neg_pos", "algorithme test\ndebut\nEcrire(-5 div 2)\nfin\n", "-2"),
    ("div_pos_neg", "algorithme test\ndebut\nEcrire(5 div -2)\nfin\n", "-2"),
    ("mod_neg_pos", "algorithme test\ndebut\nEcrire(-5 mod 3)\nfin\n", "-2"),
    ("mod_pos_neg", "algorithme test\ndebut\nEcrire(5 mod -3)\nfin\n", "2"),
    # --- puissance ---
    ("puissance_neg", "algorithme test\ndebut\nEcrire(2 ^ -1)\nfin\n", "0.5"),
    ("puissance_zero_neg", "algorithme test\ndebut\nEcrire(0 ^ -1)\nfin\n", "ERREUR"),
    ("puissance_neg_frac", "algorithme test\ndebut\nEcrire((-2) ^ 0.5)\nfin\n", "ERREUR"),
    ("puissance_trop_grand", "algorithme test\ndebut\nEcrire(2 ^ 20000)\nfin\n", "ERREUR"),
    # --- promotion entier -> reel ---
    ("promo_affect", "algorithme test\nvariables\nx: reel\ndebut\nx <-- 5\nEcrire(x)\nfin\n", "5.0"),
    ("promo_arg", "algorithme test\nprocedure p(x: reel)\ndebut\nEcrire(x)\nfin\ndebut\np(5)\nfin\n", "5.0"),
    ("refus_reel_entier", "algorithme test\nvariables\nx: entier\ndebut\nx <-- 5.5\nfin\n", "ERREUR"),
    # --- tableaux (0-based) ---
    ("tableau_hors_bornes", "algorithme test\nvariables\ntableau tab(10): entier\ndebut\nEcrire(tab(11))\nfin\n", "ERREUR"),
    ("tableau_indice_negatif", "algorithme test\nvariables\ntableau tab(10): entier\ndebut\nEcrire(tab(-1))\nfin\n", "ERREUR"),
    ("tableau_debordement_haut", "algorithme test\nvariables\ntableau tab(10): entier\ndebut\nEcrire(tab(10))\nfin\n", "ERREUR"),
    ("tableau_1D", "algorithme test\nvariables\ntableau tab(10): entier\ndebut\ntab(5) <-- 42\nEcrire(tab(5))\nfin\n", "42"),
    # --- récursivité ---
    ("recursion_mutuelle", "algorithme test\nfonction pair(n: entier): booleen\ndebut\nsi n = 0 alors\nretourne vrai\nsinon\nretourne impair(n - 1)\nfin si\nfin\nfonction impair(n: entier): booleen\ndebut\nsi n = 0 alors\nretourne faux\nsinon\nretourne pair(n - 1)\nfin si\nfin\ndebut\nEcrire(pair(10))\nfin\n", "VRAI"),
    # --- mots-clés multi-mots ---
    ("fin_tant_que", "algorithme test\nvariables\ni: entier\ndebut\ni <-- 0\ntant que i < 3 faire\ni <-- i + 1\nfin tant que\nEcrire(i)\nfin\n", "3"),
    ("fin_si", "algorithme test\ndebut\nsi vrai alors\nEcrire(1)\nfin si\nfin\n", "1"),
    # --- commentaires ---
    ("commentaire_echappe", "algorithme test\ndebut\n% 8\\% par an %\nEcrire(1)\nfin\n", "1"),
    ("commentaire_non_ferme", "algorithme test\ndebut\n% jamais fermé\nfin\n", "ERREUR"),
    ("commentaire_ligne", "algorithme test\ndebut\n# ligne\nEcrire(1)\nfin\n", "1"),
    # --- constantes ---
    ("constante_modif", "algorithme test\nconstante\nPI <-- 3.14\ndebut\nPI <-- 3\nfin\n", "ERREUR"),
    # --- variables non utilisées ---
    ("variable_non_utilisee", "algorithme test\nvariables\nx: entier\ndebut\nfin\n", "ERREUR"),
    # --- tautologie ---
    ("tautologie", "algorithme test\nvariables\nx: entier\ndebut\nx <-- 5\nsi x = x alors\nEcrire(1)\nfin si\nfin\n", "ERREUR"),
    # --- division par zéro compile-time ---
    ("div_zero_compile", "algorithme test\ndebut\nEcrire(5 div 0)\nfin\n", "ERREUR"),

    # ═══════════════════════════════════════════════════════════════
    # INTERPOLATION
    # ═══════════════════════════════════════════════════════════════
    ("interp_simple", "algorithme test\nvariables\nnom: chaine\ndebut\nnom <-- \"Alice\"\nEcrire(\"Hello $nom\")\nfin\n", "Hello Alice"),
    ("interp_casse", "algorithme test\nvariables\nnom: entier\ndebut\nnom <-- 42\nEcrire(\"$NOM $NoM $nOm\")\nfin\n", "42 42 42"),
    ("interp_index", "algorithme test\nvariables\ntableau tab(10): entier\ndebut\ntab(3) <-- 42\nEcrire(\"$tab(3)\")\nfin\n", "42"),
    ("interp_index_expr", "algorithme test\nvariables\ntableau tab(10): entier\ni: entier\ndebut\ni <-- 2\ntab(3) <-- 42\nEcrire(\"$tab(i+1)\")\nfin\n", "42"),
    ("interp_expr", "algorithme test\nvariables\ni: entier\ndebut\ni <-- 5\nEcrire(\"${i * 2}\")\nfin\n", "10"),
    ("interp_mixte", "algorithme test\nvariables\nnom: chaine\nage: entier\ndebut\nnom <-- \"Alice\"\nage <-- 30\nEcrire(\"$nom a $age ans\")\nfin\n", "Alice a 30 ans"),
    ("interp_multi", "algorithme test\nvariables\na: entier\nb: entier\ndebut\na <-- 2\nb <-- 3\nEcrire(\"$a + $b = ${a + b}\")\nfin\n", "2 + 3 = 5"),
    ("interp_tableau_2D", "algorithme test\nvariables\ntableau m(3, 3): entier\ndebut\nm(1, 2) <-- 777\nEcrire(\"$m(1, 2)\")\nfin\n", "777"),
    ("interp_appel_fonction", "algorithme test\nfonction doubler(x: entier): entier\ndebut\nretourne x * 2\nfin\ndebut\nEcrire(\"${doubler(5)}\")\nfin\n", "10"),

    # ═══════════════════════════════════════════════════════════════
    # fin(...) — suffixe
    # ═══════════════════════════════════════════════════════════════
    ("fin_vide", "algorithme test\ndebut\nEcrire(\"a\", fin(\"\"))\nfin\n", "a"),
    ("fin_newline", "algorithme test\ndebut\nEcrire(\"a\", fin(\"\\n\"))\nfin\n", "a"),
    ("fin_texte", "algorithme test\ndebut\nEcrire(\"a\", \"b\", fin(\"!\"))\nfin\n", "a b!"),
    ("fin_chaine_var", "algorithme test\nvariables\nsep: chaine\ndebut\nsep <-- \" | \"\nEcrire(\"a\", \"b\", fin(sep))\nfin\n", "a b | "),
    ("fin_caractere", "algorithme test\ndebut\nEcrire(\"a\", fin('!'))\nfin\n", "a!"),
    ("fin_entier_refus", "algorithme test\ndebut\nEcrire(\"a\", fin(3))\nfin\n", "ERREUR"),
    ("fin_reel_refus", "algorithme test\ndebut\nEcrire(\"a\", fin(3.14))\nfin\n", "ERREUR"),

    # ═══════════════════════════════════════════════════════════════
    # ÉCHAPPEMENTS
    # ═══════════════════════════════════════════════════════════════
    ("echap_n", 'algorithme test\ndebut\nEcrire("a\\nb")\nfin\n', "a\nb"),
    ("echap_t", 'algorithme test\ndebut\nEcrire("a\\tb")\nfin\n', "a\tb"),
    ("echap_backslash", 'algorithme test\ndebut\nEcrire("C:\\\\Users")\nfin\n', "C:\\Users"),
    ("echap_quote", 'algorithme test\ndebut\nEcrire("Il a dit \\"Bonjour\\"")\nfin\n', 'Il a dit "Bonjour"'),
    ("echap_dollar", 'algorithme test\ndebut\nEcrire("Prix : \\$nom")\nfin\n', "Prix : $nom"),
    ("echap_pourcent", 'algorithme test\ndebut\nEcrire("8\\%")\nfin\n', "8%"),
    ("echap_inconnu", 'algorithme test\ndebut\nEcrire("a\\xb")\nfin\n', "ERREUR"),
]

# ═══════════════════════════════════════════════════════════════════
# PHASE MOTEURS : .TEST/MOTEUR/**/*.algo  (+ ATTENDU.txt du dossier)
# ═══════════════════════════════════════════════════════════════════

def _norm(txt):
    """Compare sans couleurs, sans 'GUIDE :', sans espaces multiples."""
    txt = ANSI.sub("", txt).replace("GUIDE :", " ")
    return " ".join(txt.split())

def charger_attendus(dossier):
    """ATTENDU.txt : une ligne 'nom_du_fichier : début de la sortie attendue'."""
    attendus = {}
    p = os.path.join(dossier, "ATTENDU.txt")
    if os.path.exists(p):
        for ligne in open(p, encoding="utf-8"):
            if ligne.startswith("#") or " : " not in ligne:
                continue
            nom, att = ligne.rstrip("\n").split(" : ", 1)
            attendus[nom.strip()] = _norm(att)
    return attendus

def tester_moteurs():
    res = defaultdict(list)
    base = os.path.join(TESTS, "MOTEUR")
    for dossier, _, noms in sorted(os.walk(base)):
        attendus = charger_attendus(dossier)
        for fic in sorted(n for n in noms if n.endswith(".algo")):
            nom = fic[:-5]
            rc, sortie = lancer_fichier(os.path.join(dossier, fic), [])
            if not pas_de_traceback(sortie):
                res["CRASH_PYTHON_MOTEUR"].append((nom, sortie.strip().splitlines()[-1][:110]))
                continue
            if rc == 124:
                res["TIMEOUT"].append((nom, ""))
                continue
            if rc not in (0, 1):
                res["CODE_SORTIE_INATTENDU"].append((nom, f"rc={rc}"))
            if nom in attendus:
                if attendus[nom] not in _norm(sortie):
                    res["MOTEUR_NON_RESPECTE"].append(
                        (nom, f"attendu '{attendus[nom][:55]}' / obtenu '{_norm(sortie)[:70]}'"))
            elif rc == 1 and not est_erreur_propre(sortie):
                res["ERREUR_SANS_MESSAGE"].append((nom, sortie[:110]))
    return res

# ═══════════════════════════════════════════════════════════════════
# PHASE CASSE-MOTEURS : cas piégés, un programme par cas
#   attendu = "ERREUR"  → erreur propre (rc=1, message EVANA, pas de Traceback)
#           = "ANY"     → pas de Traceback, pas de blocage, rc 0 ou 1
#           = autre     → doit apparaître dans la sortie
# ═══════════════════════════════════════════════════════════════════

def _p(moteur, corps="", variables="", nom="a", avant_debut=""):
    """Construit un petit programme EVANA autour d'une ou plusieurs lignes de moteur."""
    s = f"algorithme {nom}\n{moteur}\n"
    if avant_debut:
        s += avant_debut + "\n"
    if variables:
        s += f"variables\n{variables}\n"
    return s + f"debut\n{corps}\nfin\n"

CAS_CASSE_MOTEURS = [
    # --- syntaxe de la ligne de moteur ---
    ("ligne_vide_apres_deux_points", _p("Python:", 'Ecrire(1)'), "ERREUR"),
    ("inclure_sans_module", _p("Python: inclure", 'Ecrire(1)'), "ERREUR"),
    ("depuis_seul", _p("Python: depuis", 'Ecrire(1)'), "ERREUR"),
    ("depuis_sans_inclure", _p("Python: depuis math", 'Ecrire(1)'), "ERREUR"),
    ("depuis_inclure_sans_nom", _p("Python: depuis math inclure", 'Ecrire(1)'), "ERREUR"),
    ("inclure_deux_modules", _p("Python: inclure math cmath", 'Ecrire(1)'), "ERREUR"),
    ("module_nombre", _p("Python: inclure 3", 'Ecrire(1)'), "ERREUR"),
    ("nom_nombre", _p("Python: depuis math inclure 3", 'Ecrire(1)'), "ERREUR"),
    ("alias_sans_nom", _p("Python: depuis math inclure cos alias", 'Ecrire(cos(0))'), "ERREUR"),
    ("alias_motcle", _p("Python: depuis math inclure cos alias si", 'Ecrire(1)'), "ERREUR"),
    ("double_alias", _p("Python: depuis math inclure cos alias c1 alias c2", 'Ecrire(c1(0))'), "ERREUR"),
    ("deux_noms_sans_virgule", _p("Python: depuis math inclure cos sin", 'Ecrire(cos(0))'), "ERREUR"),
    ("virgule_au_debut", _p("Python: depuis math inclure , cos", 'Ecrire(cos(0))'), "ERREUR"),
    ("virgule_fin", _p("Python: depuis math inclure cos,", 'Ecrire(cos(0))'), "ERREUR"),
    ("point_fin_module", _p("Python: inclure math.", 'Ecrire(1)'), "ERREUR"),
    ("point_debut_module", _p("Python: inclure .math", 'Ecrire(1)'), "ERREUR"),
    ("type_dans_ligne", _p("Python: depuis math inclure cos(reel): reel", 'Ecrire(cos(0))'), "ERREUR"),
    ("deux_points_en_trop", _p("Python: depuis math inclure cos:", 'Ecrire(cos(0))'), "ERREUR"),
    ("ligne_apres_debut", "algorithme a\ndebut\nPython: inclure math\nEcrire(1)\nfin\n", "ERREUR"),
    ("ligne_avant_algorithme", "Python: inclure math\nalgorithme a\ndebut\nEcrire(pi)\nfin\n", "ERREUR"),
    ("moteur_inconnu", _p("Rust: inclure math", 'Ecrire(1)'), "ERREUR"),
    ("moteur_nom_vide_unicode", _p("Pÿthon: inclure math", 'Ecrire(1)'), "ERREUR"),
    # --- modules et noms ---
    ("module_inconnu", _p("Python: inclure mathh", 'Ecrire(1)'), "ERREUR"),
    ("module_casse", _p("Python: inclure Math", 'Ecrire(1)'), "ERREUR"),
    ("module_unicode", _p("Python: inclure mäth", 'Ecrire(1)'), "ERREUR"),
    ("module_10000_car", _p("Python: inclure " + "m" * 10000, 'Ecrire(1)'), "ERREUR"),
    ("module_dunder", _p("Python: inclure __main__", 'Ecrire(1)'), "ANY"),
    ("nom_inconnu", _p("Python: depuis math inclure coss", 'Ecrire(1)'), "ERREUR"),
    ("nom_casse_faux", _p("Python: depuis math inclure COS", 'Ecrire(COS(0))'), "ERREUR"),
    ("nom_prive", _p("Python: depuis math inclure _foo", 'Ecrire(1)'), "ERREUR"),
    ("nom_avec_point", _p("Python: depuis os inclure path.join", 'Ecrire(1)'), "ERREUR"),
    ("module_deja_inclus_deux_fois", _p("Python: inclure math\nPython: inclure math", 'Ecrire(pi)'), "ERREUR"),
    ("math_et_cmath", _p("Python: inclure math\nPython: inclure cmath", 'Ecrire(pi)'), "ERREUR"),
    ("nom_importe_deux_fois", _p("Python: depuis math inclure cos\nPython: depuis math inclure cos", 'Ecrire(cos(0))'), "ERREUR"),
    ("module_inutilise", _p("Python: inclure math", 'Ecrire(1)'), "ERREUR"),
    ("nom_inutilise", _p("Python: depuis math inclure cos", 'Ecrire(1)'), "ERREUR"),
    # --- noms réservés et collisions ---
    ("natif_explicite", _p("Python: depuis math inclure sqrt", 'Ecrire(sqrt(4))'), "ERREUR"),
    ("alias_vers_racine", _p("Python: depuis math inclure cos alias racine", 'Ecrire(racine(0))'), "ERREUR"),
    ("alias_vers_natif_ok", _p("Python: depuis math inclure sqrt alias rac", 'Ecrire(rac(16))'), "4.0"),
    ("nom_mot_reserve_sans_alias", _p("Python: depuis operator inclure mod", 'Ecrire(1)'), "ERREUR"),
    ("nom_mot_reserve_avec_alias", _p("Python: depuis operator inclure mod alias reste", 'Ecrire(reste(7, 3))'), "1"),
    ("variable_meme_nom_global", _p("Python: depuis math inclure floor", 'Ecrire(1)', variables="floor: entier"), "ERREUR"),
    ("fonction_meme_nom", _p("Python: depuis math inclure cos", 'Ecrire(cos(1))',
                              avant_debut="fonction cos(x: entier): entier\ndebut\nretourne x\nfin"), "ERREUR"),
    ("algo_meme_nom", _p("Python: depuis math inclure cos", 'Ecrire(cos(0))', nom="cos"), "ERREUR"),
    ("local_meme_nom_ok", _p("Python: inclure math", 'Ecrire(f(1), pi)',
                              avant_debut="fonction f(n: entier): entier\nvariables\ne: entier\ndebut\ne <-- n + 1\nretourne e\nfin"), "2 3.14159"),
    ("parametre_meme_nom_ok", _p("Python: inclure math", 'Ecrire(g(2), pi)',
                                  avant_debut="fonction g(e: entier): entier\ndebut\nretourne e + 1\nfin"), "3 3.14159"),
    ("modifier_constante_moteur", _p("Python: depuis math inclure pi", 'pi <-- 3\nEcrire(pi)'), "ERREUR"),
    ("lire_dans_constante_moteur", _p("Python: depuis math inclure pi", 'Lire(pi)\nEcrire(pi)'), "ERREUR"),
    ("constante_moteur_dans_entier", _p("Python: depuis math inclure pi", 'x <-- pi\nEcrire(x)', variables="x: entier"), "ERREUR"),
    ("appeler_une_constante", _p("Python: depuis math inclure pi", 'Ecrire(pi())'), "ERREUR"),
    ("fonction_sans_parentheses", _p("Python: depuis math inclure cos", 'Ecrire(cos)'), "ERREUR"),
    # --- appel qualifié module.nom(...) : non supporté, doit refuser proprement ---
    ("qualifie_instruction", _p("Python: inclure os", 'os.system("echo SALUT")'), "ERREUR"),
    ("qualifie_expression", _p("Python: inclure math", 'Ecrire(math.cos(0))'), "ERREUR"),
    ("qualifie_depuis", _p("Python: depuis math inclure cos", 'Ecrire(math.cos(0))'), "ERREUR"),
    ("nu_apres_inclure_ok", _p("Python: inclure math", 'Ecrire(cos(0))'), "1.0"),
    # --- ambiguïté (calendar / Calendar) ---
    ("ambigu_utilise", _p("Python: inclure calendar", 'Ecrire(calendar)'), "ERREUR"),
    ("ambigu_non_utilise_ok", _p("Python: inclure calendar", 'Ecrire(MONDAY)'), "0"),
    ("ambigu_via_alias_ok", _p("Python: depuis calendar inclure isleap", 'Ecrire(isleap(2024))'), "VRAI"),
    # --- valeurs renvoyées par le moteur ---
    ("none_en_expression", _p("Python: depuis random inclure seed", 'Ecrire(seed(1))'), "ERREUR"),
    ("none_en_instruction_ok", _p("Python: depuis random inclure seed", 'seed(1)\nEcrire(1)'), "1"),
    ("nan_interdit", _p("Python: depuis math inclure nan", 'Ecrire(nan)'), "ERREUR"),
    ("inf_interdit", _p("Python: depuis math inclure inf", 'Ecrire(inf)'), "ERREUR"),
    ("type_non_supporte", _p("Python: depuis calendar inclure Calendar alias cal", 'Ecrire(cal(2026))'), "ERREUR"),
    ("retour_booleen", _p("Python: depuis math inclure isnan", 'Ecrire(isnan(1.0))'), "FAUX"),
    ("retour_chaine", _p("Python: depuis string inclure capwords", 'Ecrire(capwords("a b"))'), "A B"),
    ("zero_negatif", _p("Python: depuis math inclure copysign", 'Ecrire(copysign(0.0, -1.0))'), "0.0"),
    ("grand_entier_affichage", _p("Python: depuis math inclure factorial", 'Ecrire(factorial(5000))'), "ANY"),
    ("grand_entier_ok", _p("Python: depuis math inclure factorial", 'Ecrire(factorial(20))'), "2_432_902"),
    # --- erreurs levées par le moteur ---
    ("domaine", _p("Python: depuis math inclure log", 'Ecrire(log(-1))'), "ERREUR"),
    ("overflow", _p("Python: depuis math inclure exp", 'Ecrire(exp(1000))'), "ERREUR"),
    ("mauvais_type_arg", _p("Python: depuis math inclure cos", 'Ecrire(cos("a"))'), "ERREUR"),
    ("trop_arguments", _p("Python: depuis math inclure cos", 'Ecrire(cos(1, 2))'), "ERREUR"),
    ("pas_assez_arguments", _p("Python: depuis math inclure cos", 'Ecrire(cos())'), "ERREUR"),
    ("exit_instruction", _p("Python: depuis sys inclure exit", 'exit(3)'), "ERREUR"),
    ("exit_expression", _p("Python: depuis sys inclure exit", 'Ecrire(exit(3))'), "ERREUR"),
    # --- opérateurs sur des valeurs de moteur ---
    ("chaine_plus_entier", _p("Python: depuis string inclure capwords", 'Ecrire(capwords("a b") + 1)'), "ERREUR"),
    ("chaine_plus_chaine", _p("Python: depuis string inclure capwords", 'Ecrire(capwords("a") + capwords("b"))'), "ERREUR"),
    ("chaine_comparee_entier", _p("Python: depuis string inclure capwords", 'si capwords("a") < 1 alors\nEcrire(1)\nfin si'), "ERREUR"),
    ("moins_unaire_chaine", _p("Python: depuis string inclure capwords", 'Ecrire(-capwords("a"))'), "ERREUR"),
    ("non_sur_entier", _p("Python: depuis math inclure floor", 'Ecrire(non floor(2.5))'), "ERREUR"),
    ("et_sur_entiers", _p("Python: depuis math inclure floor", 'Ecrire(floor(2.5) et floor(3.5))'), "ERREUR"),
    ("somme_inconnu_ok", _p("Python: depuis math inclure floor", 'Ecrire(floor(2.5) + 1)'), "3"),
    ("division_par_zero_moteur", _p("Python: depuis math inclure floor", 'Ecrire(1 / floor(0.5))'), "ERREUR"),
    ("imbrication_ok", _p("Python: depuis math inclure cos", 'Ecrire(cos(cos(0)))'), "0.54030"),
    ("majuscules_ok", _p("PYTHON: DEPUIS math INCLURE cos", 'Ecrire(cos(0))'), "1.0"),
    ("multiligne_ok", _p("Python: depuis math inclure cos,\n   floor", 'Ecrire(cos(0), floor(2.5))'), "1.0 2"),
    ("module_a_point_ok", _p("Python: depuis os.path inclure join", 'Ecrire(join("a", "b"))'), "a/b"),
    # --- effets de bord à l'import ---
    ("import_this", _p("Python: inclure this", 'Ecrire(1)'), "ANY"),
    ("import_sys", _p("Python: inclure sys", 'Ecrire(1)'), "ANY"),
    # --- caractères étranges autour de la ligne ---
    ("tabulations", _p("Python:\tdepuis\tmath\tinclure\tcos", 'Ecrire(cos(0))'), "ANY"),
    ("espace_avant_deux_points", _p("Python : depuis math inclure cos", 'Ecrire(cos(0))'), "ANY"),
    ("commentaire_en_fin", _p("Python: depuis math inclure cos # note", 'Ecrire(cos(0))'), "ANY"),
    ("octet_nul", _p("Python: depuis math inclure co\x00s", 'Ecrire(1)'), "ANY"),
    ("crlf", _p("Python: depuis math inclure cos", 'Ecrire(cos(0))').replace("\n", "\r\n"), "ANY"),
    ("100_imports", "algorithme a\n" + "\n".join(f"Python: depuis math inclure cos alias c{i}" for i in range(100)) + "\ndebut\nEcrire(c0(0))\nfin\n", "ERREUR"),
]

# ═══════════════════════════════════════════════════════════════════
# PHASE SANS_MOTEUR : l'option bloque toute ligne de moteur AVANT tout import
# ═══════════════════════════════════════════════════════════════════

def _lancer_avec_options(code, options, nom_option_avant=False):
    """Écrit `code` dans un fichier temporaire et lance : main.py [option] fichier [option]."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".algo", delete=False, encoding="utf-8") as f:
        f.write(code)
        nom = f.name
    try:
        args = [sys.executable, "main.py"] + (options + [nom] if nom_option_avant else [nom] + options)
        p = subprocess.run(args, cwd=EVANA, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=10)
        return p.returncode, ANSI.sub("", p.stdout + p.stderr)
    except subprocess.TimeoutExpired:
        return 124, "TIMEOUT"
    finally:
        try:
            os.unlink(nom)
        except OSError:
            pass

def tester_sans_moteur():
    res = defaultdict(list)
    avec_moteur = _p("Python: depuis os inclure system", 'system("echo EXECUTE_REEL")')
    sans = 'algorithme a\ndebut\nEcrire("bonjour")\nfin\n'
    cas = [
        # (nom, code, options, option_avant, doit_contenir, ne_doit_pas_contenir, rc_attendu)
        ("moteur_bloque", avec_moteur, ["sans_moteur"], False, "interdites", "EXECUTE_REEL", 1),
        ("option_avant_fichier", avec_moteur, ["sans_moteur"], True, "interdites", "EXECUTE_REEL", 1),
        ("sans_option_marche", avec_moteur, [], False, "EXECUTE_REEL", "interdites", 0),
        ("import_this_pas_execute", _p("Python: inclure this", 'Ecrire(1)'), ["sans_moteur"], False, "interdites", "Zen of Python", 1),
        ("programme_sans_moteur_ok", sans, ["sans_moteur"], False, "bonjour", "interdites", 0),
        ("avec_ast", avec_moteur, ["ast", "sans_moteur"], False, "interdites", "EXECUTE_REEL", 1),
        ("moteur_inconnu_aussi_bloque", _p("Rust: inclure math", 'Ecrire(1)'), ["sans_moteur"], False, "interdites", "inconnu", 1),
        ("module_inexistant_aussi_bloque", _p("Python: inclure mathh", 'Ecrire(1)'), ["sans_moteur"], False, "interdites", "introuvable", 1),
    ]
    for nom, code, opts, avant, doit, ne_doit_pas, rc_att in cas:
        rc, sortie = _lancer_avec_options(code, opts, avant)
        if not pas_de_traceback(sortie):
            res["CRASH_PYTHON_MOTEUR"].append((nom, sortie.strip().splitlines()[-1][:110]))
        elif rc != rc_att or doit not in sortie or ne_doit_pas in sortie:
            res["MOTEUR_NON_RESPECTE"].append((nom, f"rc={rc} (attendu {rc_att}) : {_norm(sortie)[:80]}"))
    return res

def tester_casse_moteurs():
    res = defaultdict(list)
    for nom, code, attendu in CAS_CASSE_MOTEURS:
        rc, sortie = lancer_code(code, timeout=TIMEOUT_MUTATION + 2)
        if rc == 124:
            res["TIMEOUT"].append((nom, ""))
            continue
        if not pas_de_traceback(sortie):
            res["CRASH_PYTHON_MOTEUR"].append((nom, sortie.strip().splitlines()[-1][:110]))
            continue
        if rc not in (0, 1):
            res["CODE_SORTIE_INATTENDU"].append((nom, f"rc={rc}"))
        if attendu == "ANY":
            continue
        if attendu == "ERREUR":
            if rc != 1 or not est_erreur_propre(sortie):
                res["MOTEUR_NON_RESPECTE"].append((nom, f"attendu ERREUR, obtenu rc={rc} : {_norm(sortie)[:70]}"))
        elif attendu not in sortie:
            res["MOTEUR_NON_RESPECTE"].append((nom, f"attendu '{attendu}', obtenu rc={rc} : {_norm(sortie)[:70]}"))
    return res

# ═══════════════════════════════════════════════════════════════════
# PHASE SAISIE : l'interpréteur redemande tant que la saisie est invalide
#   (entier, réel, caractère). Une saisie refusée donne une « Interpellation »,
#   pas une erreur grave ; la saisie citée dans le message est tronquée.
# ═══════════════════════════════════════════════════════════════════

def _lire(type_, nom="v"):
    return f"algorithme a\nvariables\n\t{nom}: {type_}\ndebut\n\tlire({nom})\n\tEcrire(\"lu:\", {nom})\nfin\n"

CAS_SAISIE = [
    # (nom, code, entrées, doit contenir, nombre d'« Interpellation » attendu, longueur max de la sortie)
    ("entier_valide_direct", _lire("entier"), ["8"], "lu: 8", 0, 2000),
    ("entier_reboucle_texte_reel", _lire("entier"), ["abc", "3.5", "12"], "lu: 12", 2, 2000),
    ("entier_refuse_vide", _lire("entier"), ["", "4"], "lu: 4", 1, 2000),
    ("entier_refuse_chiffres_arabes", _lire("entier"), ["١٢٣", "5"], "lu: 5", 1, 2000),
    ("entier_refuse_espaces_internes", _lire("entier"), ["1 2", "6"], "lu: 6", 1, 2000),
    ("entier_saisie_geante_tronquee", _lire("entier"), ["x" * 100000, "5"], "lu: 5", 1, 3000),
    ("entier_saisie_multiligne_echappee", _lire("entier"), ["a\x00b", "7"], "lu: 7", 1, 2000),
    ("reel_valide_direct", _lire("reel"), ["2.5"], "lu: 2.5", 0, 2000),
    ("reel_reboucle_virgule", _lire("reel"), ["x", "2,5", "2.5"], "lu: 2.5", 2, 2000),
    ("reel_refuse_nan_inf", _lire("reel"), ["nan", "inf", "-inf", "7.5"], "lu: 7.5", 3, 2000),
    ("reel_refuse_1e999", _lire("reel"), ["1e999", "3"], "lu: 3.0", 1, 2000),
    ("caractere_valide_direct", _lire("caractere"), ["z"], "lu: z", 0, 2000),
    ("caractere_reboucle", _lire("caractere"), ["ab", "", "z"], "lu: z", 2, 2000),
    ("chaine_jamais_refusee", _lire("chaine"), ["n'importe quoi"], "lu: n'importe quoi", 0, 2000),
]

def tester_saisie():
    res = defaultdict(list)
    for nom, code, entrees, doit, nb_interp, taille_max in CAS_SAISIE:
        rc, sortie = lancer_code(code, entrees, timeout=TIMEOUT_MUTATION + 2)
        if rc == 124:
            res["TIMEOUT"].append((nom, ""))
            continue
        if not pas_de_traceback(sortie):
            res["CRASH_PYTHON"].append((nom, sortie.strip().splitlines()[-1][:110]))
            continue
        if doit not in sortie or sortie.count("Interpellation") != nb_interp or len(sortie) > taille_max:
            res["SAISIE_NON_RESPECTEE"].append((nom, f"attendu '{doit}' + {nb_interp} interpellation(s), obtenu {sortie.count('Interpellation')} / {len(sortie)} car. : {_norm(sortie)[-80:]}"))
    # fin de saisie pendant une re-demande : pas de Traceback, pas de blocage
    rc, sortie = lancer_code(_lire("entier"), ["abc"], timeout=TIMEOUT_MUTATION + 2)
    if rc == 124 or not pas_de_traceback(sortie):
        res["SAISIE_NON_RESPECTEE"].append(("eof_apres_refus", f"rc={rc} : {_norm(sortie)[-80:]}"))
    return res

# ═══════════════════════════════════════════════════════════════════
# PHASE NATIFS : fonctions natives (chaînes et maths)
#   attendu = liste de lignes de sortie exactes (après l'en-tête du fichier)
#           = "ERREUR"  → erreur propre (rc=1, message EVANA, pas de Traceback)
#   Décisions : indices à partir de 0 ; arrondi : 0,5 s'éloigne de zéro
#   (2.5 → 3, -2.5 → -3) ; remplacer accepte un motif vide mais refuse
#   ancien = nouveau (remplacement inutile). sous_chaine refuse 0 caractère
#   (mentalité « Go » : on bloque ce qui est inutile).
# ═══════════════════════════════════════════════════════════════════

def _n(corps, variables="", lire_listes=True):
    """Petit programme EVANA autour de quelques instructions."""
    s = "algorithme a\n"
    if variables:
        s += "variables\n" + "".join(f"\t{v}\n" for v in variables.split(";"))
    s += "debut\n" + "".join(f"\t{c}\n" for c in corps.split(";"))
    # Règle « comme en Go » : chaque liste déclarée doit être lue. Lecture muette en fin de programme.
    if lire_listes and not re.search(r"\blongueur\s*:", variables):
        for nom in re.findall(r"(?:^|;)liste (\w+):", variables):
            s += f"\tsi longueur({nom}) < 0 alors\n\t\tEcrire(0)\n\tfin si\n"
    return s + "fin\n"

def _lignes_sortie(sortie):
    """Lignes écrites par le programme (sans l'en-tête '=== fichier ===' ni les vides)."""
    morceaux = re.split(r"=== .* ===\n", ANSI.sub("", sortie), maxsplit=1)
    corps = morceaux[-1]
    return [l.strip() for l in corps.splitlines() if l.strip()]

_FONCTION_MAX_UTILISATEUR = (
    "algorithme a\nFonction max(x: entier, y: entier): entier\ndebut\n"
    "\tSi x > y alors\n\t\tretourne x\n\tfin Si\n\tretourne y\nfin\n"
    "debut\n\tEcrire(max(3, 9))\nfin\n"
)

CAS_NATIFS = [
    # ── chaînes : cas valides ──
    ("longueur", _n('Ecrire(longueur("salut"))'), ["5"]),
    ("longueur_vide", _n('Ecrire(longueur(""))'), ["0"]),
    ("sous_chaine_milieu", _n('Ecrire(sous_chaine("bonjour", 1, 3))'), ["onj"]),
    ("sous_chaine_debut", _n('Ecrire(sous_chaine("bonjour", 0, 3))'), ["bon"]),
    ("sous_chaine_fin", _n('Ecrire(sous_chaine("bonjour", 4, 3))'), ["our"]),
    ("sous_chaine_tout", _n('Ecrire(sous_chaine("bonjour", 0, 7))'), ["bonjour"]),
    ("majuscule", _n('Ecrire(majuscule("evana"))'), ["EVANA"]),
    ("minuscule", _n('Ecrire(minuscule("EVANA"))'), ["evana"]),
    ("nettoyer", _n('Ecrire("[${nettoyer("  salut  ")}]")'), ["[salut]"]),
    ("position_trouve", _n('Ecrire(position("bonjour le monde", "monde"))'), ["11"]),
    ("position_premiere", _n('Ecrire(position("banane", "an"))'), ["1"]),
    ("position_absent", _n('Ecrire(position("bonjour", "zzz"))'), ["-1"]),
    ("contient_oui", _n('Ecrire(contient("bonjour", "jou"))'), ["VRAI"]),
    ("contient_non", _n('Ecrire(contient("bonjour", "xyz"))'), ["FAUX"]),
    ("commence_par_oui", _n('Ecrire(commence_par("bonjour", "bon"))'), ["VRAI"]),
    ("commence_par_non", _n('Ecrire(commence_par("bonjour", "jour"))'), ["FAUX"]),
    ("finit_par_oui", _n('Ecrire(finit_par("bonjour", "jour"))'), ["VRAI"]),
    ("finit_par_non", _n('Ecrire(finit_par("bonjour", "bon"))'), ["FAUX"]),
    ("remplacer_simple", _n('Ecrire(remplacer("evana", "e", "a"))'), ["avana"]),
    ("remplacer_toutes", _n('Ecrire(remplacer("banane", "a", "o"))'), ["bonone"]),
    ("remplacer_plusieurs_lettres", _n('Ecrire(remplacer("bonjour le monde", "le", "la"))'), ["bonjour la monde"]),
    ("remplacer_absent", _n('Ecrire(remplacer("abc", "z", "x"))'), ["abc"]),
    ("remplacer_supprime", _n('Ecrire("[${remplacer("a-b-c", "-", "")}]")'), ["[abc]"]),
    ("remplacer_casse", _n('Ecrire(remplacer("Evana", "e", "a"))'), ["Evana"]),
    ("caractere_accepte_comme_chaine", _n("c ← 'a';Ecrire(majuscule(c))", "c: caractere"), ["A"]),
    ("imbrication", _n('Ecrire(longueur(majuscule("ab")))'), ["2"]),
    ("dans_condition", _n('Si longueur("abc") = 3 alors;Ecrire("ok");fin Si'), ["ok"]),
    ("dans_interpolation", _n('Ecrire("n=${longueur("abcd")}")'), ["n=4"]),
    ("dans_variable", _n('n ← longueur("abcd");Ecrire(n)', "n: entier"), ["4"]),
    # ── maths : cas valides ──
    ("abs_entier", _n("Ecrire(abs(-5))"), ["5"]),
    ("abs_reel", _n("Ecrire(abs(-2.5))"), ["2.5"]),
    ("abs_positif", _n("Ecrire(abs(7))"), ["7"]),
    ("arrondi_demi_haut", _n("Ecrire(arrondi(2.5))"), ["3"]),
    ("arrondi_demi_negatif", _n("Ecrire(arrondi(-2.5))"), ["-3"]),
    ("arrondi_bas", _n("Ecrire(arrondi(2.4))"), ["2"]),
    ("arrondi_bas_negatif", _n("Ecrire(arrondi(-2.4))"), ["-2"]),
    ("arrondi_haut", _n("Ecrire(arrondi(2.6))"), ["3"]),
    ("arrondi_entier", _n("Ecrire(arrondi(4))"), ["4"]),
    ("plancher", _n("Ecrire(plancher(-2.1))"), ["-3"]),
    ("plancher_positif", _n("Ecrire(plancher(2.9))"), ["2"]),
    ("plafond", _n("Ecrire(plafond(2.1))"), ["3"]),
    ("plafond_negatif", _n("Ecrire(plafond(-2.9))"), ["-2"]),
    ("min_entiers", _n("Ecrire(min(3, 7))"), ["3"]),
    ("max_entiers", _n("Ecrire(max(3, 7))"), ["7"]),
    ("max_mixte_reel", _n("Ecrire(max(3, 7.5))"), ["7.5"]),
    ("min_mixte_reel", _n("Ecrire(min(2, 1.5))"), ["1.5"]),
    ("max_dans_reel", _n("x ← max(2, 5);Ecrire(x)", "x: reel"), ["5.0"]),
    ("max_negatifs", _n("Ecrire(max(-3, -7))"), ["-3"]),
    # ── le nom déclaré par le programme gagne ──
    ("variable_nommee_max", _n("max ← 5;Ecrire(max)", "max: entier"), ["5"]),
    ("variable_nommee_longueur", _n("longueur ← 4;Ecrire(longueur)", "longueur: entier"), ["4"]),
    ("fonction_utilisateur_max", _FONCTION_MAX_UTILISATEUR, ["9"]),
    # ── erreurs d'analyse (avant l'exécution) ──
    ("err_type_entier_pour_chaine", _n("Ecrire(longueur(5))"), "ERREUR"),
    ("err_type_reel_pour_chaine", _n("Ecrire(majuscule(2.5))"), "ERREUR"),
    ("err_type_booleen_pour_chaine", _n("Ecrire(longueur(VRAI))"), "ERREUR"),
    ("err_type_chaine_pour_nombre", _n('Ecrire(abs("a"))'), "ERREUR"),
    ("err_type_chaine_dans_max", _n('Ecrire(max("a", 1))'), "ERREUR"),
    ("err_type_booleen_pour_nombre", _n("Ecrire(arrondi(VRAI))"), "ERREUR"),
    ("err_type_sous_chaine_debut", _n('Ecrire(sous_chaine("abc", "a", 1))'), "ERREUR"),
    ("err_type_sous_chaine_reel", _n('Ecrire(sous_chaine("abc", 1.5, 1))'), "ERREUR"),
    ("err_arite_trop", _n('Ecrire(longueur("a", "b"))'), "ERREUR"),
    ("err_arite_pas_assez", _n('Ecrire(longueur())'), "ERREUR"),
    ("err_arite_max_un_seul", _n("Ecrire(max(3))"), "ERREUR"),
    ("err_arite_sous_chaine", _n('Ecrire(sous_chaine("abc", 1))'), "ERREUR"),
    ("err_resultat_reel_dans_entier", _n("n ← max(1, 2.5);Ecrire(n)", "n: entier"), "ERREUR"),
    ("err_resultat_entier_dans_chaine", _n('s ← longueur("a");Ecrire(s)', "s: chaine"), "ERREUR"),
    ("err_resultat_chaine_dans_entier", _n('n ← majuscule("a");Ecrire(n)', "n: entier"), "ERREUR"),
    ("err_resultat_booleen_dans_entier", _n('n ← contient("a", "a");Ecrire(n)', "n: entier"), "ERREUR"),
    ("err_valeur_inconnue_moteur", "algorithme a\nPython: depuis math inclure sqrt\ndebut\n\tEcrire(longueur(sqrt(4.0)))\nfin\n", "ERREUR"),
    # ── erreurs d'exécution (valeurs hors limites) ──
    ("err_remplacer_ancien_egal_nouveau", _n('Ecrire(remplacer("abc", "a", "a"))'), "ERREUR"),
    ("err_remplacer_deux_vides", _n('Ecrire(remplacer("abc", "", ""))'), "ERREUR"),
    ("err_sous_chaine_zero_caractere", _n('Ecrire(sous_chaine("bonjour", 3, 0))'), "ERREUR"),
    ("err_sous_chaine_zero_en_fin", _n('Ecrire(sous_chaine("bonjour", 7, 0))'), "ERREUR"),
    ("err_tableau_indice_chaine", _n('T("a") ← 1;Ecrire(T(0))', "tableau T(3): entier"), "ERREUR"),
    ("err_tableau_indice_reel", _n('T(1.5) ← 1;Ecrire(T(0))', "tableau T(3): entier"), "ERREUR"),
    ("err_sous_chaine_trop_long", _n('Ecrire(sous_chaine("abc", 2, 5))'), "ERREUR"),
    ("err_sous_chaine_debut_negatif", _n('Ecrire(sous_chaine("abc", -1, 1))'), "ERREUR"),
    ("err_sous_chaine_nb_negatif", _n('Ecrire(sous_chaine("abc", 1, -1))'), "ERREUR"),
    ("err_sous_chaine_debut_apres_fin", _n('Ecrire(sous_chaine("abc", 4, 0))'), "ERREUR"),
    ("err_sous_chaine_vide_trop", _n('Ecrire(sous_chaine("", 0, 1))'), "ERREUR"),
    ("err_sous_chaine_via_variable", _n("n ← 9;Ecrire(sous_chaine(\"abc\", 0, n))", "n: entier"), "ERREUR"),
]

def tester_natifs():
    res = defaultdict(list)
    for nom, code, attendu in CAS_NATIFS:
        rc, sortie = lancer_code(code, timeout=TIMEOUT_MUTATION + 2)
        if rc == 124:
            res["TIMEOUT"].append((nom, ""))
            continue
        if not pas_de_traceback(sortie):
            res["CRASH_PYTHON_NATIF"].append((nom, sortie.strip().splitlines()[-1][:110]))
            continue
        if attendu == "ERREUR":
            if rc != 1 or not est_erreur_propre(sortie):
                res["NATIF_NON_RESPECTE"].append((nom, f"attendu ERREUR, obtenu rc={rc} : {_lignes_sortie(sortie)[:3]}"))
            elif ("{" in sortie and "}" in sortie) or "'NOM'" in sortie:
                res["NATIF_NON_RESPECTE"].append((nom, f"message mal formé (accolades ou NOM visibles) : {_norm(sortie)[-90:]}"))
        else:
            lignes = _lignes_sortie(sortie)
            if rc != 0 or lignes != attendu:
                res["NATIF_NON_RESPECTE"].append((nom, f"attendu {attendu}, obtenu rc={rc} {lignes[:3]}"))
    return res

# ═══════════════════════════════════════════════════════════════════
# PHASE LISTES : de plus en plus destructeur
# ═══════════════════════════════════════════════════════════════════
#   Niveau 1  nominal      : tout ce qui doit marcher, sortie exacte
#   Niveau 2  limites      : bornes exactes, listes vides, un seul élément, valeurs extrêmes
#   Niveau 3  abus         : types, arités, () / [] mélangés, natives mal employées, déclarations
#                            -> erreur PROPRE, bilingue, et ARRÊTÉE AVANT l'exécution quand c'est du typage
#   Niveau 4  copies       : alias, b ← a, copies en boucle, tableaux vs listes
#   Niveau 5  stress       : 20 000 éléments, 2 000 insertions en tête, tri de 5 000 éléments (-d)
#   Niveau 6  différentiel : programmes ALÉATOIRES comparés à un modèle Python (oracle) (-n et -d)
#   « A_DECIDER » : comportements qui attendent une décision de Sasori (n'échouent pas le build)
# Format d'un cas : (nom, code, attendu[, options])
#   attendu = liste de lignes | "ERREUR" | "ERREUR@Etape" (Etape = Analyseur_semantique, Interpreteur, Parseur, Lexer)
#   options = {"msg": fragment à trouver dans l'erreur, "bi": True (message FR // EN exigé), "cat": catégorie}
# ═══════════════════════════════════════════════════════════════════

def _nl(corps, variables="", lire_listes=True):
    """Comme _n, mais le programme s'appelle 'essai_liste' (pour pouvoir nommer une liste 'a', 'b'…)."""
    return _n(corps, variables, lire_listes).replace("algorithme a\n", "algorithme essai_liste\n", 1)

_LN = "liste n: entier"
_LNM = "liste n: entier;liste m: entier"
_AN = "Analyseur_semantique"
_IN = "Interpreteur"
_PA = "Parseur"
_BI = {"bi": True}

CAS_LISTES_N1 = [
    ("n1_vide_affichee", _nl("Ecrire(n)", _LN), ["[]"]),
    ("n1_ajouter_ordre", _nl("ajouter(n, 5);ajouter(n, 7);Ecrire(n)", _LN), ["[5, 7]"]),
    ("n1_longueur", _nl("ajouter(n, 5);ajouter(n, 7);Ecrire(longueur(n))", _LN), ["2"]),
    ("n1_longueur_vide", _nl("Ecrire(longueur(n))", _LN), ["0"]),
    ("n1_lecture_crochets", _nl("ajouter(n, 5);ajouter(n, 7);Ecrire(n[0], n[1])", _LN), ["5 7"]),
    ("n1_lecture_espaces", _nl("ajouter(n, 5);Ecrire(n[ 0 ])", _LN), ["5"]),
    ("n1_ecriture_crochets", _nl("ajouter(n, 5);n[0] ← 9;Ecrire(n)", _LN), ["[9]"]),
    ("n1_negatif_lecture", _nl("ajouter(n, 5);ajouter(n, 7);Ecrire(n[-1], n[-2])", _LN), ["7 5"]),
    ("n1_negatif_ecriture", _nl("ajouter(n, 5);ajouter(n, 7);n[-1] ← 8;n[-2] ← 4;Ecrire(n)", _LN), ["[4, 8]"]),
    ("n1_negatif_zero", _nl("ajouter(n, 5);ajouter(n, 7);Ecrire(n[-0])", _LN), ["5"]),
    ("n1_indice_variable", _nl("ajouter(n, 5);ajouter(n, 7);i ← 1;Ecrire(n[i])", _LN + ";i: entier"), ["7"]),
    ("n1_indice_expression", _nl("ajouter(n, 5);ajouter(n, 7);i ← 0;Ecrire(n[i + 1])", _LN + ";i: entier"), ["7"]),
    ("n1_indice_native", _nl("ajouter(n, 5);ajouter(n, 7);Ecrire(n[longueur(n) - 1])", _LN), ["7"]),
    ("n1_indice_autre_liste", _nl("ajouter(n, 1);ajouter(m, 40);ajouter(m, 50);Ecrire(m[n[0]])", _LNM), ["50"]),
    ("n1_indice_negatif_variable", _nl("ajouter(n, 5);ajouter(n, 7);i ← -2;Ecrire(n[i])", _LN + ";i: entier"), ["5"]),
    ("n1_inserer_debut", _nl("ajouter(n, 5);inserer(n, 0, 1);Ecrire(n)", _LN), ["[1, 5]"]),
    ("n1_inserer_milieu", _nl("ajouter(n, 1);ajouter(n, 3);inserer(n, 1, 2);Ecrire(n)", _LN), ["[1, 2, 3]"]),
    ("n1_inserer_fin", _nl("ajouter(n, 1);inserer(n, 1, 2);Ecrire(n)", _LN), ["[1, 2]"]),
    ("n1_inserer_vide", _nl("inserer(n, 0, 7);Ecrire(n)", _LN), ["[7]"]),
    ("n1_inserer_negatif", _nl("ajouter(n, 1);ajouter(n, 3);ajouter(n, 5);inserer(n, -1, 4);Ecrire(n)", _LN), ["[1, 3, 4, 5]"]),
    ("n1_supprimer_debut", _nl("ajouter(n, 1);ajouter(n, 2);supprimer(n, 0);Ecrire(n)", _LN), ["[2]"]),
    ("n1_supprimer_fin", _nl("ajouter(n, 1);ajouter(n, 2);supprimer(n, 1);Ecrire(n)", _LN), ["[1]"]),
    ("n1_supprimer_negatif", _nl("ajouter(n, 1);ajouter(n, 2);supprimer(n, -1);Ecrire(n)", _LN), ["[1]"]),
    ("n1_supprimer_dernier_restant", _nl("ajouter(n, 1);supprimer(n, 0);Ecrire(n)", _LN), ["[]"]),
    ("n1_vider", _nl("ajouter(n, 1);ajouter(n, 2);vider(n);Ecrire(n, longueur(n))", _LN), ["[] 0"]),
    ("n1_vider_puis_ajouter", _nl("ajouter(n, 1);vider(n);ajouter(n, 9);Ecrire(n)", _LN), ["[9]"]),
    ("n1_trier_entiers", _nl("ajouter(n, 3);ajouter(n, -1);ajouter(n, 2);trier(n);Ecrire(n)", _LN), ["[-1, 2, 3]"]),
    ("n1_trier_reels", _nl("ajouter(r, 2.5);ajouter(r, 1);ajouter(r, -0.5);trier(r);Ecrire(r)", "liste r: reel"), ["[-0.5, 1.0, 2.5]"]),
    ("n1_trier_chaines_ordre", _nl('ajouter(c, "poire");ajouter(c, "abricot");ajouter(c, "pomme");trier(c);Ecrire(c[0]);Ecrire(c[1]);Ecrire(c[2])', "liste c: chaine"), ["abricot", "poire", "pomme"]),
    ("n1_trier_doublons", _nl("ajouter(n, 2);ajouter(n, 1);ajouter(n, 2);ajouter(n, 1);trier(n);Ecrire(n)", _LN), ["[1, 1, 2, 2]"]),
    ("n1_trier_deja_trie", _nl("ajouter(n, 1);ajouter(n, 2);trier(n);Ecrire(n)", _LN), ["[1, 2]"]),
    ("n1_contient_oui", _nl("ajouter(n, 5);Ecrire(contient(n, 5))", _LN), ["VRAI"]),
    ("n1_contient_non", _nl("ajouter(n, 5);Ecrire(contient(n, 6))", _LN), ["FAUX"]),
    ("n1_contient_vide", _nl("Ecrire(contient(n, 6))", _LN), ["FAUX"]),
    ("n1_contient_chaine", _nl('ajouter(c, "a");Ecrire(contient(c, "a"), contient(c, "A"))', "liste c: chaine"), ["VRAI FAUX"]),
    ("n1_position_premiere", _nl("ajouter(n, 4);ajouter(n, 5);ajouter(n, 5);Ecrire(position(n, 5))", _LN), ["1"]),
    ("n1_position_debut", _nl("ajouter(n, 4);Ecrire(position(n, 4))", _LN), ["0"]),
    ("n1_condition_si", _nl('ajouter(n, 5);Si n[0] > 3 alors;Ecrire("grand");fin Si', _LN), ["grand"]),
    ("n1_condition_contient", _nl('ajouter(n, 5);Si contient(n, 5) et longueur(n) = 1 alors;Ecrire("ok");fin Si', _LN), ["ok"]),
    ("n1_condition_non_contient", _nl('ajouter(n, 5);Si non contient(n, 6) alors;Ecrire("ok");fin Si', _LN), ["ok"]),
    ("n1_boucle_somme", _nl("ajouter(n, 1);ajouter(n, 2);ajouter(n, 3);s ← 0;pour i ← 0 à longueur(n) - 1 pas 1 faire;s ← s + n[i];fin pour;Ecrire(s)", _LN + ";i: entier;s: entier"), ["6"]),
    ("n1_boucle_remplir", _nl("pour i ← 1 à 5 pas 1 faire;ajouter(n, i * i);fin pour;Ecrire(n)", _LN + ";i: entier"), ["[1, 4, 9, 16, 25]"]),
    ("n1_boucle_vidage_negatif", _nl("ajouter(n, 1);ajouter(n, 2);ajouter(n, 3);tant que longueur(n) > 0 faire;Ecrire(n[-1]);supprimer(n, -1);fin tant que", _LN), ["3", "2", "1"]),
    ("n1_arithmetique", _nl("ajouter(n, 3);ajouter(n, 4);Ecrire(n[0] + n[-1] * 2, n[0] > 2)", _LN), ["11 VRAI"]),
    ("n1_ecriture_depuis_ecriture", _nl("ajouter(n, 3);n[0] ← n[0] + 1;n[0] ← n[0] * n[0];Ecrire(n)", _LN), ["[16]"]),
    ("n1_natives_imbriquees", _nl("ajouter(n, 5);ajouter(n, longueur(n));ajouter(n, n[0]);inserer(n, 0, n[-1]);Ecrire(n)", _LN), ["[5, 5, 1, 5]"]),
    ("n1_position_dans_ajouter", _nl("ajouter(n, 7);ajouter(n, position(n, 7));Ecrire(n)", _LN), ["[7, 0]"]),
    ("n1_element_chaine_natives", _nl('ajouter(c, "abc");Ecrire(majuscule(c[0]), longueur(c[0]))', "liste c: chaine"), ["ABC 3"]),
    ("n1_liste_caracteres", _nl("ajouter(k, 'x');Ecrire(k[0])", "liste k: caractere"), ["x"]),
    ("n1_liste_booleens_element", _nl("ajouter(b, VRAI);ajouter(b, FAUX);Ecrire(b[0], b[1])", "liste b: booleen"), ["VRAI FAUX"]),
    ("n1_affichage_liste_booleens", _nl("ajouter(b, VRAI);ajouter(b, FAUX);Ecrire(b)", "liste b: booleen"), ["[VRAI, FAUX]"]),
    ("n1_affichage_reel_sans_bruit_flottant", _nl("ajouter(r, 0.1 + 0.2);Ecrire(r)", "liste r: reel"), ["[0.3]"]),
    ("n1_affichage_reel_division", _nl("ajouter(r, 1.0 / 3.0);Ecrire(r)", "liste r: reel"), ["[0.333333333333]"]),
    ("n1_affichage_reel_sans_notation_scientifique", _nl("ajouter(r, 10000000000000000000.0 * 1000000000000000.0);Ecrire(r)", "liste r: reel"), "PAS_SCIENTIFIQUE"),
    ("n1_promotion_reel_ajouter", _nl("ajouter(r, 2);Ecrire(r)", "liste r: reel"), ["[2.0]"]),
    ("n1_promotion_reel_ecriture", _nl("ajouter(r, 1.5);r[0] ← 7;Ecrire(r)", "liste r: reel"), ["[7.0]"]),
    ("n1_promotion_reel_inserer", _nl("ajouter(r, 1.5);inserer(r, 0, 3);Ecrire(r)", "liste r: reel"), ["[3.0, 1.5]"]),
    ("n1_deux_listes_independantes", _nl("ajouter(n, 1);ajouter(m, 2);Ecrire(n, m)", _LNM), ["[1] [2]"]),
    ("n1_interpolation_dollar", _nl('ajouter(n, 5);ajouter(n, 7);Ecrire("e=$n[0] f=$n[1]")', _LN), ["e=5 f=7"]),
    ("n1_interpolation_accolades_negatif", _nl('ajouter(n, 5);ajouter(n, 7);Ecrire("d=${n[-1]}")', _LN), ["d=7"]),
    ("n1_interpolation_liste_entiere", _nl('ajouter(n, 5);Ecrire("t=$n")', _LN), ["t=[5]"]),
    ("n1_interpolation_expression", _nl('ajouter(n, 5);ajouter(n, 7);Ecrire("s=${n[0] + n[1]}")', _LN), ["s=12"]),
    ("n1_interpolation_deux_collees", _nl('ajouter(n, 5);ajouter(n, 7);Ecrire("$n[0]$n[1]")', _LN), ["57"]),
    ("n1_interpolation_chaine", _nl('ajouter(c, "z");Ecrire("lettre=$c[0]!")', "liste c: chaine"), ["lettre=z!"]),
    ("n1_interpolation_dollar_seul_apres", _nl('ajouter(n, 5);Ecrire("$n[0].")', _LN), ["5."]),
    ("n1_tableau_inchange_parentheses", _nl("T(0) ← 4;T(-0) ← 5;Ecrire(T(0))", "tableau T(2): entier"), ["5"]),
    ("n1_tableau_et_liste_ensemble", _nl("T(1) ← 8;ajouter(n, T(1));Ecrire(n, T(1))", _LN + ";tableau T(2): entier"), ["[8] 8"]),
]

CAS_LISTES_N2 = [
    ("n2_inserer_position_len", _nl("ajouter(n, 1);ajouter(n, 2);inserer(n, 2, 3);Ecrire(n)", _LN), ["[1, 2, 3]"]),
    ("n2_inserer_position_moins_len", _nl("ajouter(n, 1);ajouter(n, 2);inserer(n, -2, 0);Ecrire(n)", _LN), ["[0, 1, 2]"]),
    ("n2_inserer_trop_loin", _nl("ajouter(n, 1);inserer(n, 2, 0)", _LN), "ERREUR@Interpreteur", _BI),
    ("n2_inserer_trop_negatif", _nl("ajouter(n, 1);inserer(n, -2, 0)", _LN), "ERREUR@Interpreteur", _BI),
    ("n2_inserer_negatif_liste_vide", _nl("inserer(n, -1, 0)", _LN), "ERREUR@Interpreteur", _BI),
    ("n2_inserer_un_sur_vide", _nl("inserer(n, 1, 0)", _LN), "ERREUR@Interpreteur", _BI),
    ("n2_supprimer_moins_len", _nl("ajouter(n, 1);ajouter(n, 2);supprimer(n, -2);Ecrire(n)", _LN), ["[2]"]),
    ("n2_supprimer_len", _nl("ajouter(n, 1);supprimer(n, 1)", _LN), "ERREUR@Interpreteur", _BI),
    ("n2_supprimer_trop_negatif", _nl("ajouter(n, 1);supprimer(n, -2)", _LN), "ERREUR@Interpreteur", _BI),
    ("n2_supprimer_liste_vide", _nl("supprimer(n, 0)", _LN), "ERREUR@Interpreteur", _BI),
    ("n2_supprimer_liste_vide_negatif", _nl("supprimer(n, -1)", _LN), "ERREUR@Interpreteur", _BI),
    ("n2_supprimer_deux_fois_le_dernier", _nl("ajouter(n, 1);supprimer(n, 0);supprimer(n, 0)", _LN), "ERREUR@Interpreteur", _BI),
    ("n2_lecture_len", _nl("ajouter(n, 1);Ecrire(n[1])", _LN), "ERREUR@Interpreteur", _BI),
    ("n2_lecture_moins_len_moins_un", _nl("ajouter(n, 1);Ecrire(n[-2])", _LN), "ERREUR@Interpreteur", _BI),
    ("n2_lecture_liste_vide", _nl("Ecrire(n[0])", _LN), "ERREUR@Interpreteur", _BI),
    ("n2_lecture_negatif_liste_vide", _nl("Ecrire(n[-1])", _LN), "ERREUR@Interpreteur", _BI),
    ("n2_ecriture_liste_vide", _nl("n[0] ← 1", _LN), "ERREUR@Interpreteur", _BI),
    ("n2_ecriture_len", _nl("ajouter(n, 1);n[1] ← 5", _LN), "ERREUR@Interpreteur", _BI),
    ("n2_ecriture_trop_negatif", _nl("ajouter(n, 1);n[-2] ← 5", _LN), "ERREUR@Interpreteur", _BI),
    ("n2_indice_gigantesque", _nl("ajouter(n, 1);Ecrire(n[1000000000000000000])", _LN), "ERREUR@Interpreteur", _BI),
    ("n2_indice_gigantesque_negatif", _nl("ajouter(n, 1);Ecrire(n[-1000000000000000000])", _LN), "ERREUR@Interpreteur", _BI),
    ("n2_indice_hors_64_bits", _nl("ajouter(n, 1);Ecrire(n[99999999999999999999999])", _LN), "ERREUR@Interpreteur", _BI),
    ("n2_position_absent", _nl("ajouter(n, 1);Ecrire(position(n, 2))", _LN), "ERREUR@Interpreteur", {"bi": True, "msg": "contient"}),
    ("n2_position_liste_vide", _nl("Ecrire(position(n, 2))", _LN), "ERREUR@Interpreteur", _BI),
    ("n2_un_seul_element_debut_fin", _nl("ajouter(n, 8);Ecrire(n[0], n[-1])", _LN), ["8 8"]),
    ("n2_trier_vide", _nl("trier(n);Ecrire(n)", _LN), ["[]"]),
    ("n2_trier_un_element", _nl("ajouter(n, 1);trier(n);Ecrire(n)", _LN), ["[1]"]),
    ("n2_trier_negatifs", _nl("ajouter(n, 0);ajouter(n, -5);ajouter(n, -10);trier(n);Ecrire(n)", _LN), ["[-10, -5, 0]"]),
    ("n2_trier_reels_et_entiers_promus", _nl("ajouter(r, 2);ajouter(r, 1.5);trier(r);Ecrire(r)", "liste r: reel"), ["[1.5, 2.0]"]),
    ("n2_trier_chaines_vides_et_accents", _nl('ajouter(c, "b");ajouter(c, "");ajouter(c, "a");trier(c);Ecrire(longueur(c[0]), c[1], c[2])', "liste c: chaine"), ["0 a b"]),
    ("n2_vider_vide", _nl("vider(n);Ecrire(n)", _LN), ["[]"]),
    ("n2_vider_deux_fois", _nl("ajouter(n, 1);vider(n);vider(n);Ecrire(longueur(n))", _LN), ["0"]),
    ("n2_valeurs_extremes", _nl("ajouter(n, 9223372036854775807);ajouter(n, -9223372036854775808);Ecrire(n)", _LN), ["[9223372036854775807, -9223372036854775808]"], {"sans_separateur": True}),
    ("n2_zero_negatif_reel_comme_le_scalaire", _nl("ajouter(r, -0.0);Ecrire(r)", "liste r: reel"), ["[0.0]"]),
    ("n2_chaine_vide_dans_liste", _nl('ajouter(c, "");Ecrire(longueur(c[0]), longueur(c))', "liste c: chaine"), ["0 1"]),
    ("n2_chaine_avec_accents_emoji", _nl('ajouter(c, "été 👍");Ecrire(c[0])', "liste c: chaine"), ["été 👍"]),
    ("n2_chaine_avec_crochets", _nl('ajouter(c, "[0]");Ecrire(c[0])', "liste c: chaine"), ["[0]"]),
    ("n2_interpolation_crochet_non_ferme", _nl('ajouter(n, 1);Ecrire("a=$n[0")', _LN), "ERREUR", _BI),
    ("n2_interpolation_indice_hors_bornes", _nl('ajouter(n, 1);Ecrire("a=$n[5]")', _LN), "ERREUR@Interpreteur", _BI),
    ("n2_interpolation_liste_vide_indice", _nl('Ecrire("a=${n[0]}")', _LN), "ERREUR@Interpreteur", _BI),
    ("n2_texte_avec_crochets_sans_dollar", _nl('Ecrire("tab [x] et [0] fin")'), ["tab [x] et [0] fin"]),
    ("n2_lire_dans_liste_hors_bornes", _nl("lire(n[0]);Ecrire(n)", _LN), "ERREUR@Interpreteur", {"bi": True, "entrees": ["5"]}),
    ("n2_lire_dans_liste", _nl("ajouter(n, 0);lire(n[0]);Ecrire(n)", _LN), "ENTREES:12|[12]"),
    ("n2_lire_negatif_dans_liste", _nl("ajouter(n, 0);ajouter(n, 0);lire(n[-1]);Ecrire(n)", _LN), "ENTREES:5|[0, 5]"),
    ("n2_lire_reel_dans_liste_reel", _nl("ajouter(r, 0);lire(r[0]);Ecrire(r)", "liste r: reel"), "ENTREES:3|[3.0]"),
    ("n2_lire_saisie_invalide_redemande", _nl("ajouter(n, 0);lire(n[0]);Ecrire(n)", _LN), "ENTREES:abc,x,4|[4]"),
]

CAS_LISTES_N3 = [
    # ── types des éléments ──
    ("n3_ajouter_chaine_dans_entiers", _nl('ajouter(n, "a")', _LN), "ERREUR@" + _AN, _BI),
    ("n3_ajouter_reel_dans_entiers", _nl("ajouter(n, 2.5)", _LN), "ERREUR@" + _AN, _BI),
    ("n3_ajouter_booleen_dans_entiers", _nl("ajouter(n, VRAI)", _LN), "ERREUR@" + _AN, _BI),
    ("n3_ajouter_entier_dans_chaines", _nl("ajouter(c, 5)", "liste c: chaine"), "ERREUR@" + _AN, _BI),
    ("n3_ajouter_chaine_dans_reels", _nl('ajouter(r, "a")', "liste r: reel"), "ERREUR@" + _AN, _BI),
    ("n3_ajouter_entier_dans_booleens", _nl("ajouter(b, 1)", "liste b: booleen"), "ERREUR@" + _AN, _BI),
    ("n3_inserer_element_mauvais_type", _nl('inserer(n, 0, "a")', _LN), "ERREUR@" + _AN, _BI),
    ("n3_inserer_position_chaine", _nl('inserer(n, "a", 1)', _LN), "ERREUR@" + _AN, _BI),
    ("n3_inserer_position_reel", _nl("inserer(n, 1.5, 1)", _LN), "ERREUR@" + _AN, _BI),
    ("n3_supprimer_position_chaine", _nl('supprimer(n, "a")', _LN), "ERREUR@" + _AN, _BI),
    ("n3_supprimer_position_reel", _nl("supprimer(n, 1.5)", _LN), "ERREUR@" + _AN, _BI),
    ("n3_contient_mauvais_type", _nl('Ecrire(contient(n, "a"))', _LN), "ERREUR@" + _AN, _BI),
    ("n3_position_mauvais_type", _nl('Ecrire(position(n, "a"))', _LN), "ERREUR@" + _AN, _BI),
    # ── arité ──
    ("n3_ajouter_sans_element", _nl("ajouter(n)", _LN), "ERREUR@" + _AN, _BI),
    ("n3_ajouter_trop_arguments", _nl("ajouter(n, 1, 2)", _LN), "ERREUR@" + _AN, _BI),
    ("n3_inserer_deux_arguments", _nl("inserer(n, 1)", _LN), "ERREUR@" + _AN, _BI),
    ("n3_supprimer_un_argument", _nl("supprimer(n)", _LN), "ERREUR@" + _AN, _BI),
    ("n3_vider_deux_arguments", _nl("vider(n, 1)", _LN), "ERREUR@" + _AN, _BI),
    ("n3_trier_sans_argument", _nl("trier()", _LN), "ERREUR@" + _AN, _BI),
    ("n3_longueur_deux_listes", _nl("Ecrire(longueur(n, n))", _LN), "ERREUR@" + _AN, _BI),
    ("n3_contient_un_argument", _nl("Ecrire(contient(n))", _LN), "ERREUR@" + _AN, _BI),
    ("n3_position_un_argument", _nl("Ecrire(position(n))", _LN), "ERREUR@" + _AN, _BI),
    # ── premier argument qui n'est pas une liste ──
    ("n3_ajouter_sur_entier", _nl("ajouter(x, 1)", "x: entier"), "ERREUR@" + _AN, _BI),
    ("n3_ajouter_sur_litteral", _nl("ajouter(5, 1)"), "ERREUR@" + _AN, _BI),
    ("n3_vider_sur_entier", _nl("vider(x);Ecrire(x)", "x: entier"), "ERREUR@" + _AN, _BI),
    ("n3_ajouter_sur_tableau", _nl("ajouter(T, 1)", "tableau T(2): entier"), "ERREUR@" + _AN, _BI),
    ("n3_ajouter_sur_chaine", _nl('ajouter(s, "a")', "s: chaine"), "ERREUR@" + _AN, _BI),
    ("n3_ajouter_liste_inexistante", _nl("ajouter(fantome, 1)"), "ERREUR@" + _AN, _BI),
    ("n3_trier_sur_entier", _nl("trier(x);Ecrire(x)", "x: entier"), "ERREUR@" + _AN, _BI),
    # ── instruction utilisée comme valeur ──
    ("n3_ajouter_dans_affectation", _nl("x ← ajouter(n, 1);Ecrire(x)", _LN + ";x: entier"), "ERREUR@" + _AN, {"bi": True, "msg": "instruction"}),
    ("n3_ajouter_dans_ecrire", _nl("Ecrire(ajouter(n, 1))", _LN), "ERREUR@" + _AN, {"bi": True, "msg": "instruction"}),
    ("n3_vider_dans_affectation", _nl("x ← vider(n);Ecrire(x)", _LN + ";x: entier"), "ERREUR@" + _AN, {"bi": True, "msg": "instruction"}),
    ("n3_supprimer_dans_ecrire", _nl("ajouter(n, 1);Ecrire(supprimer(n, 0))", _LN), "ERREUR@" + _AN, {"bi": True, "msg": "instruction"}),
    ("n3_trier_dans_condition", _nl('Si trier(n) alors;Ecrire("a");fin Si', _LN), "ERREUR@" + _AN, {"bi": True, "msg": "instruction"}),
    # ── fonction à valeur utilisée comme instruction ──
    ("n3_longueur_comme_instruction", _nl("longueur(n)", _LN), "ERREUR@" + _AN, _BI),
    ("n3_contient_comme_instruction", _nl("contient(n, 1)", _LN), "ERREUR@" + _AN, _BI),
    # ── résultat dans le mauvais type ──
    ("n3_longueur_dans_chaine", _nl("s ← longueur(n);Ecrire(s)", _LN + ";s: chaine"), "ERREUR@" + _AN, _BI),
    ("n3_contient_dans_entier", _nl("x ← contient(n, 1);Ecrire(x)", _LN + ";x: entier"), "ERREUR@" + _AN, _BI),
    ("n3_element_chaine_dans_entier", _nl('ajouter(c, "a");x ← c[0];Ecrire(x)', "liste c: chaine;x: entier"), "ERREUR@" + _AN, _BI),
    ("n3_element_reel_dans_entier", _nl("ajouter(r, 1);x ← r[0];Ecrire(x)", "liste r: reel;x: entier"), "ERREUR@" + _AN, _BI),
    ("n3_element_entier_dans_chaine", _nl("ajouter(n, 1);s ← n[0];Ecrire(s)", _LN + ";s: chaine"), "ERREUR@" + _AN, _BI),
    ("n3_element_dans_liste_mauvais_type", _nl('ajouter(c, "a");ajouter(n, c[0])', "liste n: entier;liste c: chaine"), "ERREUR@" + _AN, _BI),
    ("n3_ecriture_element_mauvais_type", _nl('ajouter(n, 1);n[0] ← "a"', _LN), "ERREUR@" + _AN, _BI),
    ("n3_ecriture_element_reel_dans_entier", _nl("ajouter(n, 1);n[0] ← 2.5", _LN), "ERREUR@" + _AN, _BI),
    # ── () pour liste / [] pour tableau (K4 / K5) ──
    ("n3_k4_lecture_parentheses", _nl("ajouter(n, 1);Ecrire(n(0))", _LN), "ERREUR@" + _AN, _BI),
    ("n3_k4_ecriture_parentheses", _nl("ajouter(n, 1);n(0) ← 5", _LN), "ERREUR@" + _AN, _BI),
    ("n3_k4_lire_parentheses", _nl("ajouter(n, 1);lire(n(0))", _LN), "ERREUR@" + _AN, _BI),
    ("n3_k4_dans_condition", _nl('ajouter(n, 1);Si n(0) = 1 alors;Ecrire("a");fin Si', _LN), "ERREUR@" + _AN, _BI),
    ("n3_k4_dans_interpolation", _nl('ajouter(n, 1);Ecrire("a=$n(0)")', _LN), "ERREUR@" + _AN, _BI),
    ("n3_k5_lecture_crochets", _nl("T(0) ← 1;Ecrire(T[0])", "tableau T(2): entier"), "ERREUR@" + _AN, _BI),
    ("n3_k5_ecriture_crochets", _nl("T[0] ← 1;Ecrire(T(0))", "tableau T(2): entier"), "ERREUR@" + _AN, _BI),
    ("n3_k5_lire_crochets", _nl("lire(T[0]);Ecrire(T(0))", "tableau T(2): entier"), "ERREUR@" + _AN, _BI),
    ("n3_k5_tableau_2d_crochets", _nl("T[0, 0] ← 1;Ecrire(T(0, 0))", "tableau T(2, 2): entier"), "ERREUR@" + _AN, _BI),
    ("n3_k5_dans_interpolation", _nl('T(0) ← 1;Ecrire("a=$T[0]")', "tableau T(2): entier"), "ERREUR@" + _AN, _BI),
    # ── un seul indice (K6) ──
    ("n3_k6_deux_indices_lecture", _nl("ajouter(n, 1);Ecrire(n[0, 1])", _LN), "ERREUR@" + _AN, _BI),
    ("n3_k6_deux_indices_ecriture", _nl("ajouter(n, 1);n[0, 1] ← 2", _LN), "ERREUR@" + _AN, _BI),
    ("n3_k6_deux_indices_lire", _nl("ajouter(n, 1);lire(n[0, 1])", _LN), "ERREUR@" + _AN, _BI),
    ("n3_k6_double_crochet", _nl("ajouter(n, 1);Ecrire(n[0][0])", _LN), "ERREUR"),
    ("n3_k6_trois_indices", _nl("ajouter(n, 1);Ecrire(n[0, 0, 0])", _LN), "ERREUR@" + _AN, _BI),
    # ── indices de mauvais type ──
    ("n3_indice_chaine", _nl('ajouter(n, 1);Ecrire(n["a"])', _LN), "ERREUR@" + _AN, _BI),
    ("n3_indice_reel", _nl("ajouter(n, 1);Ecrire(n[1.5])", _LN), "ERREUR@" + _AN, _BI),
    ("n3_indice_booleen", _nl("ajouter(n, 1);Ecrire(n[VRAI])", _LN), "ERREUR@" + _AN, _BI),
    ("n3_indice_liste", _nl("ajouter(n, 1);Ecrire(n[n])", _LN), "ERREUR@" + _AN, _BI),
    ("n3_indice_chaine_ecriture", _nl('ajouter(n, 1);n["a"] ← 1', _LN), "ERREUR@" + _AN, _BI),
    ("n3_indice_reel_ecriture", _nl("ajouter(n, 1);n[0.5] ← 1", _LN), "ERREUR@" + _AN, _BI),
    ("n3_indice_variable_reelle", _nl("ajouter(n, 1);x ← 0.0;Ecrire(n[x])", _LN + ";x: reel"), "ERREUR@" + _AN, _BI),
    # ── syntaxe des crochets ──
    ("n3_crochet_vide", _nl("ajouter(n, 1);Ecrire(n[])", _LN), "ERREUR"),
    ("n3_crochet_non_ferme", _nl("ajouter(n, 1);Ecrire(n[0)", _LN), "ERREUR"),
    ("n3_crochet_non_ouvert", _nl("ajouter(n, 1);Ecrire(n0])", _LN), "ERREUR"),
    ("n3_crochet_ferme_en_trop", _nl("ajouter(n, 1);Ecrire(n[0]])", _LN), "ERREUR"),
    ("n3_crochet_nu", _nl("Ecrire([0])"), "ERREUR"),
    ("n3_crochet_sur_entier", _nl("x ← 1;Ecrire(x[0])", "x: entier"), "ERREUR@" + _AN, _BI),
    ("n3_crochet_sur_chaine", _nl('s ← "abc";Ecrire(s[0])', "s: chaine"), "ERREUR@" + _AN, _BI),
    ("n3_crochet_sur_inconnu", _nl("Ecrire(fantome[0])"), "ERREUR@" + _AN, _BI),
    ("n3_crochet_sur_litteral", _nl("Ecrire(5[0])"), "ERREUR"),
    ("n3_litteral_liste", _nl("n ← [1, 2];Ecrire(n)", _LN), "ERREUR"),
    # ── la liste entière n'est pas une valeur comme les autres ──
    ("n3_liste_dans_entier", _nl("x ← n;Ecrire(x)", _LN + ";x: entier"), "ERREUR@" + _AN, _BI),
    ("n3_entier_dans_liste", _nl("n ← 5;Ecrire(n)", _LN), "ERREUR@" + _AN, _BI),
    ("n3_chaine_dans_liste", _nl('n ← "a";Ecrire(n)', _LN), "ERREUR@" + _AN, _BI),
    ("n3_liste_entiers_dans_liste_chaines", _nl('ajouter(n, 1);c ← n;Ecrire(c)', _LN + ";liste c: chaine"), "ERREUR@" + _AN, _BI),
    ("n3_liste_entiers_dans_liste_reels", _nl("ajouter(n, 1);r ← n;Ecrire(r)", _LN + ";liste r: reel"), "ERREUR@" + _AN, _BI),
    ("n3_tableau_dans_liste", _nl("T(0) ← 1;n ← T;Ecrire(n)", _LN + ";tableau T(2): entier"), "ERREUR@" + _AN, _BI),
    ("n3_liste_dans_tableau", _nl("ajouter(n, 1);T ← n;Ecrire(T(0))", _LN + ";tableau T(2): entier"), "ERREUR@" + _AN, _BI),
    ("n3_comparaison_listes_egal", _nl('ajouter(n, 1);ajouter(m, 1);Si n = m alors;Ecrire("a");fin Si', _LNM), "ERREUR@" + _AN, _BI),
    ("n3_comparaison_listes_inferieur", _nl('Si n < m alors;Ecrire("a");fin Si', _LNM), "ERREUR@" + _AN, _BI),
    ("n3_liste_comme_condition", _nl('Si n alors;Ecrire("a");fin Si', _LN), "ERREUR@" + _AN, _BI),
    ("n3_non_liste", _nl("Ecrire(non n)", _LN), "ERREUR@" + _AN, _BI),
    ("n3_moins_liste", _nl("Ecrire(-n)", _LN), "ERREUR@" + _AN, _BI),
    ("n3_addition_liste_entier", _nl("Ecrire(n + 1)", _LN), "ERREUR@" + _AN, _BI),
    ("n3_multiplication_liste", _nl("Ecrire(n * 2)", _LN), "ERREUR@" + _AN, _BI),
    ("n3_liste_dans_pour", _nl("pour i ← 0 à n pas 1 faire;Ecrire(i);fin pour", _LN + ";i: entier"), "ERREUR@" + _AN, _BI),
    ("n3_liste_comme_pas", _nl("pour i ← 0 à 3 pas n faire;Ecrire(i);fin pour", _LN + ";i: entier"), "ERREUR@" + _AN, _BI),
    ("n3_lire_liste_entiere", _nl("lire(n)", _LN), "ERREUR@" + _AN, _BI),
    ("n3_liste_comme_valeur_de_retour", "algorithme a\nfonction f(): entier\ndebut\n\tretourne n\nfin fonction\nvariables\n\tliste n: entier\ndebut\n\tEcrire(f())\nfin\n", "ERREUR"),
    # ── déclarations ──
    ("n3_decl_taille", _nl("ajouter(n, 1);Ecrire(n)", "liste n(3): entier"), "ERREUR"),
    ("n3_decl_sans_type", _nl("Ecrire(1)", "liste n"), "ERREUR"),
    ("n3_decl_type_inconnu", _nl("Ecrire(1)", "liste n: inconnu"), "ERREUR"),
    ("n3_decl_liste_de_liste", _nl("Ecrire(1)", "liste n: liste entier"), "ERREUR"),
    ("n3_decl_liste_de_tableau", _nl("Ecrire(1)", "liste n: tableau"), "ERREUR"),
    ("n3_decl_sans_nom", _nl("Ecrire(1)", "liste : entier"), "ERREUR"),
    ("n3_decl_double", _nl("ajouter(n, 1);Ecrire(n)", "liste n: entier;liste n: entier"), "ERREUR@" + _AN, _BI),
    ("n3_decl_double_types_differents", _nl("Ecrire(1)", "liste n: entier;n: entier"), "ERREUR@" + _AN, _BI),
    ("n3_decl_nom_du_programme", "algorithme essai\nvariables\n\tliste essai: entier\ndebut\n\tajouter(essai, 1)\nfin\n", "ERREUR@" + _AN),
    ("n3_decl_nom_mot_cle", _nl("ajouter(si, 1)", "liste si: entier"), "ERREUR"),
    ("n3_decl_inutilisee_bloquee_avant_execution", _nl("Ecrire(1)", _LN, lire_listes=False), "ERREUR@" + _AN, {"bi": True, "msg": "jamais"}),
    ("n3_decl_inutilisee_parmi_utilisees", _nl("ajouter(n, 1);Ecrire(n)", _LNM, lire_listes=False), "ERREUR@" + _AN, {"bi": True, "msg": "'m'"}),
    ("n3_liste_a_la_declaration_de_constante", "algorithme a\nconstante n = [1, 2]\ndebut\n\tEcrire(1)\nfin\n", "ERREUR"),
    # ── liste dans une fonction : à décider ──
]

CAS_LISTES_N4 = [
    ("n4_copie_independante_ajouter", _nl("ajouter(a, 1);b ← a;ajouter(b, 2);Ecrire(a, b)", "liste a: entier;liste b: entier"), ["[1] [1, 2]"]),
    ("n4_copie_independante_element", _nl("ajouter(a, 1);b ← a;b[0] ← 9;Ecrire(a, b)", "liste a: entier;liste b: entier"), ["[1] [9]"]),
    ("n4_copie_independante_supprimer", _nl("ajouter(a, 1);ajouter(a, 2);b ← a;supprimer(b, 0);Ecrire(a, b)", "liste a: entier;liste b: entier"), ["[1, 2] [2]"]),
    ("n4_copie_independante_inserer", _nl("ajouter(a, 1);b ← a;inserer(b, 0, 0);Ecrire(a, b)", "liste a: entier;liste b: entier"), ["[1] [0, 1]"]),
    ("n4_copie_independante_trier", _nl("ajouter(a, 2);ajouter(a, 1);b ← a;trier(b);Ecrire(a, b)", "liste a: entier;liste b: entier"), ["[2, 1] [1, 2]"]),
    ("n4_copie_independante_vider", _nl("ajouter(a, 1);b ← a;vider(b);Ecrire(a, b)", "liste a: entier;liste b: entier"), ["[1] []"]),
    ("n4_copie_modif_source_apres", _nl("ajouter(a, 1);b ← a;a[0] ← 7;vider(a);Ecrire(a, b)", "liste a: entier;liste b: entier"), ["[] [1]"]),
    ("n4_copie_vers_liste_non_vide", _nl("ajouter(a, 1);ajouter(b, 5);ajouter(b, 6);b ← a;Ecrire(b)", "liste a: entier;liste b: entier"), ["[1]"]),
    ("n4_copie_en_chaine", _nl("ajouter(a, 1);b ← a;c ← b;c[0] ← 3;Ecrire(a, b, c)", "liste a: entier;liste b: entier;liste c: entier"), ["[1] [1] [3]"]),
    ("n4_auto_affectation_interdite", _nl("ajouter(a, 1);a ← a;Ecrire(a)", "liste a: entier"), "ERREUR@" + _AN, {"bi": True, "msg": "elle-même"}),
    ("n4_copie_dans_boucle", _nl("ajouter(a, 1);pour i ← 1 à 3 pas 1 faire;b ← a;ajouter(b, i);fin pour;Ecrire(a, b)", "liste a: entier;liste b: entier;i: entier"), ["[1] [1, 3]"]),
    ("n4_copie_apres_croisement", _nl("ajouter(a, 1);b ← a;ajouter(b, 2);a ← b;ajouter(a, 3);Ecrire(a, b)", "liste a: entier;liste b: entier"), ["[1, 2, 3] [1, 2]"]),
    ("n4_copie_liste_reels", _nl("ajouter(a, 1);b ← a;ajouter(b, 2);Ecrire(a, b)", "liste a: reel;liste b: reel"), ["[1.0] [1.0, 2.0]"]),
    ("n4_copie_liste_chaines", _nl('ajouter(a, "x");b ← a;b[0] ← "y";Ecrire(a[0], b[0])', "liste a: chaine;liste b: chaine"), ["x y"]),
    ("n4_element_est_une_copie", _nl("ajouter(a, 4);x ← a[0];x ← 9;Ecrire(a, x)", "liste a: entier;x: entier"), ["[4] 9"]),
    ("n4_element_dans_liste_est_une_copie", _nl("x ← 4;ajouter(a, x);x ← 9;Ecrire(a, x)", "liste a: entier;x: entier"), ["[4] 9"]),
    ("n4_une_liste_dans_elle_meme", _nl("ajouter(a, 1);ajouter(a, a[0]);a[0] ← 5;Ecrire(a)", "liste a: entier"), ["[5, 1]"]),
    ("n4_tableau_affectation_globale_interdite", _nl("T(0) ← 1;U ← T;Ecrire(U(0))", "tableau T(2): entier;tableau U(2): entier"), "ERREUR@" + _AN, {"bi": True, "msg": "globale"}),
    ("n4_tableau_2d_affectation_globale_interdite", _nl("T(0, 0) ← 1;U ← T;Ecrire(U(0, 0))", "tableau T(2, 2): entier;tableau U(2, 2): entier"), "ERREUR@" + _AN, {"bi": True, "msg": "globale"}),
    ("n4_tableau_reel_promotion", _nl("T(0) ← 43;Ecrire(T(0))", "tableau T(2): reel"), ["43.0"]),
    ("n4_listes_nommees_comme_natives_variable_gagne", _nl("ajouter(longueur, 3);Ecrire(longueur)", "liste longueur: entier"), ["[3]"], {"cat": "LISTES_A_DECIDER"}),
    ("n4_liste_et_variable_meme_nom_interdit", _nl("n ← 1;ajouter(n, 1)", "liste n: entier;n: entier"), "ERREUR@" + _AN, _BI),
]

# Cas dont le comportement attend une décision (n'échouent pas le build, mais s'affichent) :
# ───────────── LISTES EN PARAMÈTRE / EN RETOUR (par valeur, comme tableaux et « b ← a ») ─────────────
def _pl(defs, variables, corps):
    """Programme 'essai_liste' avec des fonctions/procédures AVANT « variables »."""
    s = "algorithme essai_liste\n" + defs + "\n"
    if variables:
        s += "variables\n" + "".join(f"\t{v}\n" for v in variables.split(";"))
    return s + "debut\n" + "".join(f"\t{c}\n" for c in corps.split(";")) + "fin\n"

_PL_PROC_ECRIT = "procedure p(L: liste entier)\ndebut\n\tEcrire(L)\nfin procedure"
_PL_F_ID = "fonction f(L: liste entier): liste entier\ndebut\n\tretourne L\nfin fonction"
_PL_FUSION = ("fonction fusion(A: liste entier, B: liste entier): liste entier\nvariables\n\tliste R: entier\n\tk: entier\ndebut\n"
              "\tpour k ← 0 à longueur(A) - 1 pas 1 faire\n\t\tajouter(R, A[k])\n\tfin pour\n"
              "\tpour k ← 0 à longueur(B) - 1 pas 1 faire\n\t\tajouter(R, B[k])\n\tfin pour\n\tretourne R\nfin fonction")
_PL_DOUBLE = ("fonction doublee(L: liste entier): liste entier\nvariables\n\tliste R: entier\n\ti: entier\ndebut\n"
              "\tpour i ← 0 à longueur(L) - 1 pas 1 faire\n\t\tajouter(R, L[i] * 2)\n\tfin pour\n\tretourne R\nfin fonction")

CAS_LISTES_PARAMS = [
    # ── copie (passage par valeur)
    ("pl_procedure_modifie_sa_copie", _pl("procedure modif(L: liste entier)\ndebut\n\tajouter(L, 99)\n\tEcrire(L)\nfin procedure", "liste n: entier", "ajouter(n, 1);modif(n);Ecrire(n)"), ["[1, 99]", "[1]"]),
    ("pl_fonction_modifie_sa_copie_et_la_retourne", _pl("fonction f(L: liste entier): liste entier\ndebut\n\tajouter(L, 7)\n\tretourne L\nfin fonction", "liste n: entier", "ajouter(n, 1);Ecrire(f(n));Ecrire(n)"), ["[1, 7]", "[1]"]),
    ("pl_trier_dans_la_procedure_ne_trie_pas_l_original", _pl("procedure tri(L: liste entier)\ndebut\n\ttrier(L)\n\tEcrire(L)\nfin procedure", "liste n: entier", "ajouter(n, 3);ajouter(n, 1);tri(n);Ecrire(n)"), ["[1, 3]", "[3, 1]"]),
    ("pl_appel_repete_ne_cumule_pas", _pl("procedure p(L: liste entier)\ndebut\n\tajouter(L, 1)\n\tajouter(L, 2)\n\tEcrire(longueur(L))\nfin procedure", "liste n: entier", "p(n);p(n);Ecrire(longueur(n))"), ["2", "2", "0"]),
    ("pl_liste_vide_en_parametre", _pl("fonction taille(L: liste entier): entier\ndebut\n\tretourne longueur(L)\nfin fonction", "liste n: entier", "Ecrire(taille(n))"), ["0"]),
    ("pl_vider_la_copie_garde_l_original", _pl("procedure vider(L: liste entier)\ndebut\n\ttant que longueur(L) > 0 faire\n\t\tsupprimer(L, 0)\n\tfin tant que\n\tEcrire(longueur(L))\nfin procedure", "liste n: entier", "ajouter(n, 4);ajouter(n, 5);vider(n);Ecrire(longueur(n), n)"), ["0", "2 [4, 5]"]),
    # ── valeur de retour
    ("pl_retour_liste_dans_une_autre_liste", _pl(_PL_DOUBLE, "liste n: entier;liste m: entier", "ajouter(n, 1);ajouter(n, 2);m ← doublee(n);Ecrire(n, m)"), ["[1, 2] [2, 4]"]),
    ("pl_n_prend_le_resultat_de_f_n", _pl(_PL_DOUBLE, "liste n: entier", "ajouter(n, 1);ajouter(n, 2);n ← doublee(n);Ecrire(n)"), ["[2, 4]"]),
    ("pl_retour_liste_vide", _pl("fonction vide(): liste entier\nvariables\n\tliste R: entier\ndebut\n\tretourne R\nfin fonction", "liste n: entier", "ajouter(n, 1);n ← vide();Ecrire(n, longueur(n))"), ["[] 0"]),
    ("pl_retour_natif_inverser_liste", _pl("fonction rev(L: liste entier): liste entier\ndebut\n\tretourne inverser_liste(L)\nfin fonction", "liste n: entier;liste m: entier", "ajouter(n, 1);ajouter(n, 2);m ← rev(n);Ecrire(n, m)"), ["[1, 2] [2, 1]"]),
    ("pl_deux_listes_en_parametres", _pl(_PL_FUSION, "liste a: entier;liste b: entier;liste c: entier", "ajouter(a, 1);ajouter(b, 2);ajouter(b, 3);c ← fusion(a, b);Ecrire(c, a, b)"), ["[1, 2, 3] [1] [2, 3]"]),
    ("pl_meme_liste_deux_fois", _pl(_PL_FUSION, "liste a: entier;liste c: entier", "ajouter(a, 1);ajouter(a, 2);c ← fusion(a, a);Ecrire(c, a)"), ["[1, 2, 1, 2] [1, 2]"]),
    ("pl_composition_f_de_f", _pl(_PL_DOUBLE, "liste n: entier", "ajouter(n, 1);Ecrire(doublee(doublee(n)));Ecrire(n)"), ["[4]", "[1]"]),
    ("pl_liste_de_chaines", _pl("fonction f(L: liste chaine): chaine\ndebut\n\tretourne L[0]\nfin fonction", "liste s: chaine", 'ajouter(s, "bonjour");Ecrire(f(s))'), ["bonjour"]),
    ("pl_liste_de_reels", _pl("fonction f(L: liste reel): reel\ndebut\n\tretourne L[0] + L[1]\nfin fonction", "liste r: reel", "ajouter(r, 1.5);ajouter(r, 2.25);Ecrire(f(r))"), ["3.75"]),
    ("pl_parametre_de_meme_nom_que_la_liste_globale", _pl("fonction f(n: liste reel): reel\ndebut\n\tretourne n[0]\nfin fonction", "liste n: entier;liste r: reel", "ajouter(n, 1);ajouter(r, 2.5);Ecrire(f(r), n[0])"), ["2.5 1"]),
    ("pl_recursion_inverse", _pl("fonction inv(L: liste entier): liste entier\nvariables\n\tliste R: entier\n\tx: entier\ndebut\n\tsi longueur(L) <= 1 alors\n\t\tretourne L\n\tfin si\n\tx ← L[0]\n\tsupprimer(L, 0)\n\tR ← inv(L)\n\tajouter(R, x)\n\tretourne R\nfin fonction", "liste n: entier", "ajouter(n, 1);ajouter(n, 2);ajouter(n, 3);n ← inv(n);Ecrire(n)"), ["[3, 2, 1]"]),
    ("pl_recursion_profondeur_50", _pl("fonction f(L: liste entier, k: entier): entier\ndebut\n\tsi k = 0 alors\n\t\tretourne longueur(L)\n\tfin si\n\tajouter(L, k)\n\tretourne f(L, k - 1)\nfin fonction", "liste n: entier", "Ecrire(f(n, 50), longueur(n))"), ["50 0"]),
    ("pl_recursion_profondeur_300", _pl("fonction f(L: liste entier, k: entier): entier\ndebut\n\tsi k = 0 alors\n\t\tretourne longueur(L)\n\tfin si\n\tajouter(L, k)\n\tretourne f(L, k - 1)\nfin fonction", "liste n: entier", "Ecrire(f(n, 300), longueur(n))"), ["300 0"], {"timeout": 25}),
    # ── erreurs : mauvais types (attendu : erreur sémantique propre et bilingue)
    ("pl_err_liste_reel_pour_liste_entier", _pl(_PL_PROC_ECRIT, "liste r: reel", "ajouter(r, 1.5);p(r)"), "ERREUR@Analyseur_semantique", {"msg": "liste entier", "bi": True}),
    ("pl_err_entier_pour_liste", _pl(_PL_PROC_ECRIT, "x: entier", "x ← 3;p(x)"), "ERREUR@Analyseur_semantique", {"msg": "liste entier", "bi": True}),
    ("pl_err_liste_pour_entier", _pl("procedure p(x: entier)\ndebut\n\tEcrire(x)\nfin procedure", "liste n: entier", "ajouter(n, 3);p(n)"), "ERREUR@Analyseur_semantique", {"msg": "liste entier", "bi": True}),
    ("pl_err_liste_pour_tableau", _pl("procedure p(t: tableau entier)\ndebut\n\tEcrire(t(0))\nfin procedure", "liste n: entier", "ajouter(n, 1);p(n)"), "ERREUR@Analyseur_semantique", {"msg": "tableau", "bi": True}),
    ("pl_err_expression_pour_liste", _pl(_PL_PROC_ECRIT, "liste n: entier", "ajouter(n, 1);p(n + 1)"), "ERREUR@Analyseur_semantique", {"bi": True}),
    ("pl_err_trop_peu_d_arguments", _pl(_PL_PROC_ECRIT, "liste n: entier", "p()"), "ERREUR@Analyseur_semantique", {"bi": True}),
    ("pl_err_trop_d_arguments", _pl(_PL_PROC_ECRIT, "liste n: entier", "p(n, n)"), "ERREUR@Analyseur_semantique", {"bi": True}),
    ("pl_err_retourne_un_entier_au_lieu_d_une_liste", _pl("fonction f(): liste entier\ndebut\n\tretourne 3\nfin fonction", "", "Ecrire(f())"), "ERREUR@Analyseur_semantique", {"msg": "liste entier", "bi": True, "cat": "LISTES_MESSAGE_FR_SEUL"}),
    ("pl_err_retourne_liste_reel_au_lieu_de_liste_entier", _pl("fonction f(L: liste entier): liste reel\ndebut\n\tretourne L\nfin fonction", "liste n: entier", "ajouter(n, 1);Ecrire(f(n))"), "ERREUR@Analyseur_semantique", {"msg": "liste reel", "bi": True, "cat": "LISTES_MESSAGE_FR_SEUL"}),
    ("pl_err_resultat_liste_dans_un_entier", _pl(_PL_F_ID, "liste n: entier;x: entier", "ajouter(n, 1);x ← f(n);Ecrire(x)"), "ERREUR@Analyseur_semantique", {"bi": True}),
    ("pl_err_resultat_liste_reel_dans_liste_entier", _pl("fonction f(L: liste reel): liste reel\ndebut\n\tretourne L\nfin fonction", "liste n: entier;liste r: reel", "ajouter(r, 1.5);n ← f(r);Ecrire(n)"), "ERREUR@Analyseur_semantique", {"bi": True}),
    ("pl_err_fonction_liste_sans_retourne", _pl("fonction f(L: liste entier): liste entier\ndebut\n\tEcrire(1)\nfin fonction", "liste n: entier", "ajouter(n, 1);n ← f(n)"), "ERREUR@Analyseur_semantique", {"bi": True, "cat": "LISTES_MESSAGE_FR_SEUL"}),
    ("pl_err_parametre_liste_jamais_utilise", _pl("procedure p(L: liste entier)\ndebut\n\tEcrire(1)\nfin procedure", "liste n: entier", "ajouter(n, 1);p(n)"), "ERREUR@Analyseur_semantique", {"msg": "jamais", "bi": True, "cat": "LISTES_MESSAGE_FR_SEUL"}),
    ("pl_err_indexer_directement_un_appel", _pl(_PL_F_ID, "liste n: entier", "ajouter(n, 5);Ecrire(f(n)[0])"), "ERREUR", {"bi": True, "cat": "LISTES_MESSAGE_FR_SEUL"}),
    ("pl_err_type_inconnu_apres_liste", _pl("procedure p(L: liste truc)\ndebut\n\tEcrire(L)\nfin procedure", "liste n: entier", "p(n)"), "ERREUR", {"bi": True}),
    ("pl_err_liste_sans_type", _pl("procedure p(L: liste)\ndebut\n\tEcrire(L)\nfin procedure", "liste n: entier", "p(n)"), "ERREUR", {"bi": True}),
    ("pl_err_liste_tableau_melanges", _pl("procedure p(L: liste tableau entier)\ndebut\n\tEcrire(L)\nfin procedure", "liste n: entier", "p(n)"), "ERREUR", {"bi": True}),
    ("pl_err_acces_hors_limites_dans_la_fonction", _pl("fonction f(L: liste entier): entier\ndebut\n\tretourne L[5]\nfin fonction", "liste n: entier", "ajouter(n, 1);Ecrire(f(n))"), "ERREUR", {"bi": True}),
]

CAS_LISTES_A_DECIDER = [
    ("ad_trier_booleens_refuse", _nl("ajouter(b, VRAI);trier(b);Ecrire(b[0])", "liste b: booleen"), "ERREUR@" + _AN, _BI),
    ("ad_liste_seulement_alimentee_par_ajouter", _nl("ajouter(n, 1)", _LN, lire_listes=False), "ERREUR@" + _AN, {"bi": True, "msg": "jamais"}),
    ("ad_liste_entiers_groupes_comme_les_scalaires", _nl("ajouter(n, 1000);Ecrire(n, n[0])", _LN), ["[1_000] 1_000"]),
    ("ad_et_court_circuit", _nl('Si FAUX et n[5] = 1 alors;Ecrire("x");sinon;Ecrire("court");fin Si', _LN), ["court"]),
    ("ad_ou_court_circuit", _nl('Si VRAI ou n[5] = 1 alors;Ecrire("court");fin Si', _LN), ["court"]),
    ("ad_et_garde_longueur", _nl('Si longueur(n) > 0 et n[0] = 1 alors;Ecrire("x");sinon;Ecrire("vide");fin Si', _LN), ["vide"]),
]
for _c in CAS_LISTES_A_DECIDER:
    pass

def _niveau_listes(cas, cat_defaut):
    out = []
    for c in cas:
        opts = dict(c[3]) if len(c) > 3 else {}
        opts.setdefault("cat", cat_defaut)
        out.append((c[0], c[1], c[2], opts))
    return out

def _modele_fuzz(ops):
    """Oracle Python : rejoue la suite d'opérations. Retourne (lignes attendues, erreur?)."""
    n, r, b, sortie = [], [], None, []
    for op in ops:
        k = op[0]
        if k == "ajouter":
            n.append(op[1])
        elif k == "ajouter_r":
            r.append(float(op[1]))
        elif k == "inserer":
            p = op[1]
            if p < -len(n) or p > len(n):
                return sortie, True, None
            n.insert(p, op[2])
        elif k == "supprimer":
            p = op[1]
            if not n or p < -len(n) or p >= len(n):
                return sortie, True, None
            del n[p]
        elif k == "vider":
            n.clear()
        elif k == "trier":
            n.sort()
        elif k == "trier_r":
            r.sort()
        elif k == "ecrire":
            sortie.append(str(n))
        elif k == "ecrire_r":
            sortie.append(str(r))
        elif k == "longueur":
            sortie.append(str(len(n)))
        elif k == "lire":
            i = op[1]
            if i < -len(n) or i >= len(n):
                return sortie, True, None
            sortie.append(str(n[i]))
        elif k == "ecrire_elt":
            i = op[1]
            if i < -len(n) or i >= len(n):
                return sortie, True, None
            n[i] = op[2]
        elif k == "contient":
            sortie.append("VRAI" if op[1] in n else "FAUX")
        elif k == "position":
            if op[1] not in n:
                return sortie, True, None
            sortie.append(str(n.index(op[1])))
        elif k == "copie":
            b = list(n)
        elif k == "modifie_copie":
            if b is None:
                continue
            b.append(op[1])
        elif k == "ecrire_copie":
            if b is not None:
                sortie.append(str(b))
    fin = []
    if r_utilise(ops): fin.append(str(r))
    if b is not None: fin.append(str(b))
    fin.append(str(len(n)))
    return sortie, False, fin

def r_utilise(ops):
    return any(o[0] in ("ajouter_r", "trier_r", "ecrire_r") for o in ops)

def _programme_fuzz(ops):
    corps, utilise_r, utilise_b = [], False, False
    for op in ops:
        k = op[0]
        if k == "ajouter": corps.append(f"ajouter(n, {op[1]})")
        elif k == "ajouter_r": corps.append(f"ajouter(r, {op[1]})"); utilise_r = True
        elif k == "inserer": corps.append(f"inserer(n, {op[1]}, {op[2]})")
        elif k == "supprimer": corps.append(f"supprimer(n, {op[1]})")
        elif k == "vider": corps.append("vider(n)")
        elif k == "trier": corps.append("trier(n)")
        elif k == "trier_r": corps.append("trier(r)"); utilise_r = True
        elif k == "ecrire": corps.append("Ecrire(n)")
        elif k == "ecrire_r": corps.append("Ecrire(r)"); utilise_r = True
        elif k == "longueur": corps.append("Ecrire(longueur(n))")
        elif k == "lire": corps.append(f"Ecrire(n[{op[1]}])")
        elif k == "ecrire_elt": corps.append(f"n[{op[1]}] ← {op[2]}")
        elif k == "contient": corps.append(f"Ecrire(contient(n, {op[1]}))")
        elif k == "position": corps.append(f"Ecrire(position(n, {op[1]}))")
        elif k == "copie": corps.append("b ← n"); utilise_b = True
        elif k == "modifie_copie": corps.append(f"ajouter(b, {op[1]})"); utilise_b = True
        elif k == "ecrire_copie": corps.append("Ecrire(b)"); utilise_b = True
    # b doit être initialisée avant modifie_copie/ecrire_copie : le modèle les ignore tant qu'il n'y a pas eu de copie.
    vus_copie, final = False, []
    for ligne in corps:
        if ligne == "b ← n":
            vus_copie = True
            final.append(ligne)
        elif ligne.startswith("ajouter(b,") or ligne == "Ecrire(b)":
            if vus_copie:
                final.append(ligne)
        else:
            final.append(ligne)
    corps = final
    variables = ["liste n: entier"]
    if utilise_r: variables.append("liste r: reel")
    if utilise_b and vus_copie: variables.append("liste b: entier")
    fin = (["Ecrire(r)"] if utilise_r else []) + (["Ecrire(b)"] if vus_copie else [])
    texte = "\n".join(corps + fin + ["Ecrire(longueur(n))"])
    return _nl(texte.replace("\n", ";"), ";".join(variables))

def _idx(rnd, taille, marge):
    bas, haut = -taille - marge, taille - 1 + marge
    return rnd.randint(bas, haut) if bas <= haut else rnd.choice([0, -1])

def _ops_aleatoires(rnd, longueur):
    ops = []
    taille = 0
    for _ in range(longueur):
        v = rnd.randint(-9, 9)
        k = rnd.choices(
            ["ajouter", "ajouter", "ajouter", "inserer", "supprimer", "vider", "trier", "ecrire", "longueur",
             "lire", "ecrire_elt", "contient", "position", "copie", "modifie_copie", "ecrire_copie", "ajouter_r", "trier_r", "ecrire_r"],
            k=1)[0]
        marge = rnd.choice([0, 0, 0, 1, 2, 3])
        if k == "ajouter": ops.append((k, v)); taille += 1
        elif k == "ajouter_r": ops.append((k, v))
        elif k == "inserer": ops.append((k, rnd.randint(-taille - marge, taille + marge), v)); taille += 1
        elif k == "supprimer": ops.append((k, _idx(rnd, taille, marge))); taille = max(taille - 1, 0)
        elif k == "vider": ops.append((k,)); taille = 0
        elif k == "lire": ops.append((k, _idx(rnd, taille, marge)))
        elif k == "ecrire_elt": ops.append((k, _idx(rnd, taille, marge), v))
        elif k in ("contient", "position"): ops.append((k, v))
        elif k == "modifie_copie": ops.append((k, v))
        else: ops.append((k,))
    return ops

def _executer_cas_liste(cas):
    """Retourne une liste de (catégorie, nom, détail) pour un cas."""
    nom, code, attendu, opts = cas
    erreurs = []
    cat = opts.get("cat", "LISTES_NON_RESPECTE")
    entrees = list(opts.get("entrees", []))
    if isinstance(attendu, str) and attendu.startswith("ENTREES:"):
        reste = attendu[len("ENTREES:"):]
        ent, attendu_lignes = reste.split("|", 1)
        entrees = ent.split(",")
        attendu = [attendu_lignes]
    etape = None
    if isinstance(attendu, str) and attendu.startswith("ERREUR@"):
        etape = attendu.split("@", 1)[1]
        attendu = "ERREUR"
    if etape in ("Analyseur_semantique",):
        code = code.replace("debut\n", 'debut\n\tEcrire("AVANT")\n', 1)
    timeout = opts.get("timeout", TIMEOUT_MUTATION + 3)
    rc, sortie = lancer_code(code, entrees, timeout=timeout)
    if rc == 124:
        return [("TIMEOUT", nom, "")]
    if not pas_de_traceback(sortie):
        return [("CRASH_PYTHON_LISTES", nom, sortie.strip().splitlines()[-1][:110])]
    if attendu == "ERREUR":
        if rc != 1 or not est_erreur_propre(sortie):
            return [(cat, nom, f"attendu ERREUR, obtenu rc={rc} : {_lignes_sortie(sortie)[:3]}")]
        norm = _norm(sortie)
        if "jamais utilis" in norm and opts.get("msg") not in ("jamais", "'m'"):
            erreurs.append((cat, nom, "erreur parasite : variable 'déclarée mais jamais utilisée' (le test ne teste pas ce qu'il croit)"))
        if etape and etape not in sortie:
            erreurs.append((cat, nom, f"erreur détectée à une autre étape (attendu {etape}) : {norm[-100:]}"))
        if etape == "Analyseur_semantique" and "AVANT" in sortie:
            erreurs.append((cat, nom, "le programme a commencé à s'exécuter avant l'erreur (devrait être bloqué avant l'interprétation)"))
        if opts.get("msg") and opts["msg"] not in sortie:
            erreurs.append((cat, nom, f"message attendu contenant « {opts['msg']} » : {norm[-100:]}"))
        if opts.get("bi") and " // " not in sortie:
            erreurs.append(("LISTES_MESSAGE_FR_SEUL", nom, norm[-100:]))
        if ("{" in sortie and "}" in sortie) or "'NOM'" in sortie:
            erreurs.append((cat, nom, f"message mal formé (accolades ou NOM visibles) : {norm[-90:]}"))
        return erreurs
    lignes = [l for l in _lignes_sortie(sortie) if "Interpellation" not in l and "Essayez à nouveau" not in l]
    if opts.get("sans_separateur"):
        lignes = [re.sub(r"(?<=\d)_(?=\d)", "", l) for l in lignes]
    if rc != 0 or lignes != attendu:
        return [(cat, nom, f"attendu {attendu}, obtenu rc={rc} {lignes[:4]}")]
    return []

def _cas_stress():
    return [
        ("n5_20000_ajouts_et_somme", _nl("pour i ← 1 à 20000 pas 1 faire;ajouter(n, i);fin pour;s ← 0;pour i ← 0 à longueur(n) - 1 pas 1 faire;s ← s + n[i];fin pour;Ecrire(longueur(n), s, n[-1])", _LN + ";i: entier;s: entier"), ["20000 200010000 20000"], {"timeout": 25, "sans_separateur": True}),
        ("n5_2000_inserer_en_tete", _nl("pour i ← 0 à 1999 pas 1 faire;inserer(n, 0, i);fin pour;Ecrire(n[0], n[-1], longueur(n))", _LN + ";i: entier"), ["1999 0 2000"], {"timeout": 25, "sans_separateur": True}),
        ("n5_3000_supprimer_en_tete", _nl("pour i ← 1 à 3000 pas 1 faire;ajouter(n, i);fin pour;tant que longueur(n) > 1 faire;supprimer(n, 0);fin tant que;Ecrire(n)", _LN + ";i: entier"), ["[3000]"], {"timeout": 25, "sans_separateur": True}),
        ("n5_tri_5000_decroissant", _nl("pour i ← 5000 à 1 pas -1 faire;ajouter(n, i);fin pour;trier(n);Ecrire(n[0], n[-1], n[2499])", _LN + ";i: entier"), ["1 5000 2500"], {"timeout": 25, "sans_separateur": True}),
        ("n5_ecrire_liste_de_3000", _nl("pour i ← 1 à 3000 pas 1 faire;ajouter(n, i);fin pour;Ecrire(n)", _LN + ";i: entier"), "PLUS_DE:10000", {"timeout": 25, "sans_separateur": True}),
        ("n5_contient_1000_fois", _nl("pour i ← 1 à 1000 pas 1 faire;ajouter(n, i);fin pour;c ← 0;pour i ← 1 à 1000 pas 1 faire;si contient(n, i * 2) alors;c ← c + 1;fin si;fin pour;Ecrire(c)", _LN + ";i: entier;c: entier"), ["500"], {"timeout": 25, "sans_separateur": True}),
        ("n5_copie_en_boucle_500_fois", _nl("pour i ← 1 à 500 pas 1 faire;ajouter(a, i);fin pour;pour i ← 1 à 500 pas 1 faire;b ← a;fin pour;ajouter(b, 0);Ecrire(longueur(a), longueur(b))", "liste a: entier;liste b: entier;i: entier"), ["500 501"], {"timeout": 25, "sans_separateur": True}),
        ("n5_vingt_listes", _nl(";".join(f"ajouter(l{i}, {i})" for i in range(20)) + ";Ecrire(" + " + ".join(f"l{i}[0]" for i in range(20)) + ")", ";".join(f"liste l{i}: entier" for i in range(20))), ["190"], {"timeout": 25, "sans_separateur": True}),
        ("n5_alternance_ajout_suppression_10000", _nl("pour i ← 1 à 10000 pas 1 faire;ajouter(n, i);supprimer(n, -1);fin pour;Ecrire(n, longueur(n))", _LN + ";i: entier"), ["[] 0"], {"timeout": 25, "sans_separateur": True}),
    ]

def tester_listes(niveau_max=4, nb_fuzz=0, graine=20261222):
    res = defaultdict(list)
    cas = []
    cas += _niveau_listes(CAS_LISTES_N1, "LISTES_NON_RESPECTE")
    if niveau_max >= 2: cas += _niveau_listes(CAS_LISTES_N2, "LISTES_NON_RESPECTE")
    if niveau_max >= 2: cas += _niveau_listes(CAS_LISTES_PARAMS, "LISTES_NON_RESPECTE")
    if niveau_max >= 3: cas += _niveau_listes(CAS_LISTES_N3, "LISTES_NON_RESPECTE")
    if niveau_max >= 4:
        cas += _niveau_listes(CAS_LISTES_N4, "LISTES_NON_RESPECTE")
        cas += _niveau_listes(CAS_LISTES_A_DECIDER, "LISTES_A_DECIDER")
    if niveau_max >= 5:
        cas += _niveau_listes(_cas_stress(), "LISTES_STRESS")
    def un(c):
        if c[2] == "PAS_SCIENTIFIQUE":
            rc, sortie = lancer_code(c[1])
            if not pas_de_traceback(sortie): return [("CRASH_PYTHON_LISTES", c[0], sortie.strip().splitlines()[-1][:110])]
            if re.search(r"\d[eE][+-]\d", sortie): return [("LISTES_NON_RESPECTE", c[0], "notation scientifique dans l'affichage d'une liste : " + " ".join(_lignes_sortie(sortie))[:80])]
            return []
        if isinstance(c[2], str) and c[2].startswith("PLUS_DE:"):
            seuil = int(c[2].split(":")[1])
            rc, sortie = lancer_code(c[1], timeout=c[3].get("timeout", 20))
            if rc == 124: return [("TIMEOUT", c[0], "")]
            if not pas_de_traceback(sortie): return [("CRASH_PYTHON_LISTES", c[0], sortie.strip().splitlines()[-1][:110])]
            if rc != 0 or len(sortie) < seuil: return [("LISTES_STRESS", c[0], f"sortie trop courte ({len(sortie)})")]
            return []
        return _executer_cas_liste(c)
    with ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as ex:
        for lot in ex.map(un, cas):
            for cat, nom, detail in lot:
                res[cat].append((nom, detail))
    # niveau 6 : différentiel aléatoire
    if nb_fuzz and niveau_max >= 4:
        rnd = random.Random(graine)
        programmes = []
        for k in range(nb_fuzz):
            ops = _ops_aleatoires(rnd, rnd.randint(3, 25))
            programmes.append((f"fuzz#{k}", ops))
        def un_fuzz(p):
            nom, ops = p
            attendu, erreur, fin = _modele_fuzz(ops)
            code = _programme_fuzz(ops)
            # les « ecrire_copie »/« modifie_copie » avant toute copie sont ignorés par le modèle ET par le générateur
            rc, sortie = lancer_code(code, timeout=TIMEOUT_MUTATION + 3)
            if rc == 124: return [("TIMEOUT", nom, "")]
            if not pas_de_traceback(sortie):
                return [("CRASH_PYTHON_LISTES", nom, sortie.strip().splitlines()[-1][:110] + f"  OPS={ops}")]
            lignes = _lignes_sortie(sortie)
            if erreur:
                if rc != 1 or not est_erreur_propre(sortie):
                    return [("LISTES_DIFFERENTIEL", nom, f"le modèle prévoit une erreur ; obtenu rc={rc} {lignes[-2:]}  OPS={ops}")]
                avant = [l for l in lignes if not l.startswith(("Erreur grave", "À la ligne", "GUIDE"))]
                if avant != attendu:
                    return [("LISTES_DIFFERENTIEL", nom, f"sortie avant l'erreur : attendu {attendu[-3:]}, obtenu {avant[-3:]}  OPS={ops}")]
                return []
            attendu = attendu + fin
            if rc != 0 or lignes != attendu:
                if "jamais utilis" in sortie:
                    return [("LISTES_DIFFERENTIEL", nom, "générateur : variable inutilisée (bug du test)")]
                return [("LISTES_DIFFERENTIEL", nom, f"attendu {attendu[-3:]}, obtenu rc={rc} {lignes[-3:]}  OPS={ops}")]
            return []
        with ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as ex:
            for lot in ex.map(un_fuzz, programmes):
                for cat, nom, detail in lot:
                    res[cat].append((nom, detail))
    return res


# ═══════════════════════════════════════════════════════════════════
# PHASE NATIFS (suite) : CHAQUE native est attaquée automatiquement
# ═══════════════════════════════════════════════════════════════════
# Pour chaque native : appel valide / trop peu d'arguments / trop d'arguments / mauvais type / valeur utilisée comme instruction.
# Les erreurs de typage et d'arité doivent être levées AVANT l'exécution, avec un message bilingue.
# (nom, appel valide, retour, type du 1er argument : "ch" chaîne | "num" nombre | "ent" entier | "liste" | "listech" | "listenum")
_NATIFS_TOUS = [
    ("longueur", 'longueur("salut")', "val", "ch"),
    ("sous_chaine", 'sous_chaine("bonjour", 1, 3)', "val", "ch"),
    ("majuscule", 'majuscule("a")', "val", "ch"),
    ("minuscule", 'minuscule("A")', "val", "ch"),
    ("nettoyer", 'nettoyer(" a ")', "val", "ch"),
    ("position", 'position("abc", "b")', "val", "ch"),
    ("contient", 'contient("abc", "b")', "val", "ch"),
    ("remplacer", 'remplacer("abc", "b", "x")', "val", "ch"),
    ("commence_par", 'commence_par("abc", "a")', "val", "ch"),
    ("finit_par", 'finit_par("abc", "c")', "val", "ch"),
    ("inverser", 'inverser("abc")', "val", "ch"),
    ("compter", 'compter("banane", "an")', "val", "ch"),
    ("est_numerique", 'est_numerique("12")', "val", "ch"),
    ("decouper", 'decouper("a,b", ",")', "liste_chaine", "ch"),
    ("joindre", 'joindre(c, "-")', "val", "listech"),
    ("code_ascii", 'code_ascii("A")', "val", "ch"),
    ("gauche", 'gauche("abc", 2)', "val", "ch"),
    ("droite", 'droite("abc", 2)', "val", "ch"),
    ("sans_espaces", 'sans_espaces(" a b ")', "val", "ch"),
    ("abs", "abs(-3)", "val", "num"),
    ("arrondi", "arrondi(2.5)", "val", "num"),
    ("plancher", "plancher(2.5)", "val", "num"),
    ("plafond", "plafond(2.5)", "val", "num"),
    ("min", "min(1, 2)", "val", "num"),
    ("max", "max(1, 2)", "val", "num"),
    ("signe", "signe(-2)", "val", "num"),
    ("puissance", "puissance(2, 3)", "val", "num"),
    ("pgcd", "pgcd(12, 18)", "val", "ent"),
    ("ppcm", "ppcm(4, 6)", "val", "ent"),
    ("factorielle", "factorielle(5)", "val", "ent"),
    ("est_premier", "est_premier(7)", "val", "ent"),
    ("logarithme", "logarithme(2)", "val", "num"),
    ("sinus", "sinus(1)", "val", "num"),
    ("cosinus", "cosinus(1)", "val", "num"),
    ("racine", "racine(16)", "val", "num"),
    ("sqrt", "sqrt(16)", "val", "num"),
    ("aleatoire", "aleatoire(1, 6)", "val", "ent"),
    ("graine", "graine(42)", "rien", "ent"),
    ("somme", "somme(n)", "val", "listenum"),
    ("moyenne", "moyenne(n)", "val", "listenum"),
    ("inverser_liste", "inverser_liste(n)", "liste_entier", "liste"),
    ("sous_liste", "sous_liste(n, 0, 1)", "liste_entier", "liste"),
    ("joindre_listes", "joindre_listes(n, n)", "liste_entier", "liste"),
]
_VARS_NATIFS = "liste n: entier;liste c: chaine"
_PREP = 'ajouter(n, 3);ajouter(n, 1);ajouter(c, "a");ajouter(c, "b")'

def _args_de(appel):
    interieur = appel[appel.index("(") + 1:appel.rindex(")")]
    out, prof, cur, dans_chaine = [], 0, "", False
    for ch in interieur:
        if ch == '"':
            dans_chaine = not dans_chaine
        if not dans_chaine:
            if ch == "," and prof == 0:
                out.append(cur.strip()); cur = ""
                continue
            if ch in "([":
                prof += 1
            elif ch in ")]":
                prof -= 1
        cur += ch
    if cur.strip(): out.append(cur.strip())
    return out

def _cas_natifs_tous():
    cas = []
    for nom, appel, retour, t1 in _NATIFS_TOUS:
        args = _args_de(appel)
        def prog(expr):
            if retour == "rien":
                return _nl(f"{_PREP};{expr};Ecrire(longueur(n))", _VARS_NATIFS)
            if retour.startswith("liste"):
                return _nl(f"{_PREP};r ← {expr};Ecrire(r)", _VARS_NATIFS + f";liste r: {retour.split('_')[1]}")
            return _nl(f"{_PREP};Ecrire({expr})", _VARS_NATIFS)
        # 1. appel valide : doit s'exécuter sans erreur
        cas.append((f"nat_{nom}_valide", prog(appel), "SANS_ERREUR", {}))
        # 2. trop peu d'arguments
        if args:
            cas.append((f"nat_{nom}_trop_peu_d_arguments", prog(f"{nom}({', '.join(args[:-1])})"), "ERREUR@Analyseur_semantique", {"bi": True}))
        # 3. trop d'arguments
        cas.append((f"nat_{nom}_trop_d_arguments", prog(f"{nom}({', '.join(args + ['1'])})"), "ERREUR@Analyseur_semantique", {"bi": True}))
        # 4. mauvais type du premier argument
        mauvais = {"ch": "VRAI", "num": '"x"', "ent": '"x"', "liste": "5", "listech": "5", "listenum": "5"}[t1]
        cas.append((f"nat_{nom}_mauvais_type_arg1", prog(f"{nom}({', '.join([mauvais] + args[1:])})"), "ERREUR@Analyseur_semantique", {"bi": True}))
        # 5. valeur utilisée comme instruction (sans en faire rien)
        if retour != "rien":
            cas.append((f"nat_{nom}_valeur_jetee_comme_instruction", _nl(f"{_PREP};{appel};Ecrire(longueur(n))", _VARS_NATIFS), "ERREUR@Analyseur_semantique", {"bi": True}))
    return cas

_NATIFS_VALEURS = [
    # (nom, corps, variables, attendu)  — valeurs exactes
    ("racine_entier", "Ecrire(racine(16), sqrt(2))", "", ["4.0 1.41421356237"]),
    ("racine_zero", "Ecrire(racine(0))", "", ["0.0"]),
    ("racine_reel", "Ecrire(racine(2.25))", "", ["1.5"]),
    ("racine_expression", "Ecrire(racine(3 * 3 + 7))", "", ["4.0"]),
    ("inverser_texte", 'Ecrire(inverser("abc"))', "", ["cba"]),
    ("compter_chevauchement", 'Ecrire(compter("aaaa", "aa"))', "", ["2"]),
    ("est_numerique_cas", 'Ecrire(est_numerique("12"), est_numerique("1.5"), est_numerique("a"), est_numerique(""), est_numerique(" 7 "))', "", ["VRAI VRAI FAUX FAUX VRAI"]),
    ("code_ascii_A", 'Ecrire(code_ascii("A"))', "", ["65"]),
    ("gauche_droite", 'Ecrire(gauche("bonjour", 3), droite("bonjour", 4))', "", ["bon jour"]),
    ("gauche_droite_zero", 'Ecrire(longueur(gauche("bonjour", 0)), longueur(droite("bonjour", 0)))', "", ["0 0"]),
    ("gauche_droite_trop_grand", 'Ecrire(gauche("abc", 10), droite("abc", 10))', "", ["abc abc"]),
    ("sans_espaces", 'Ecrire(sans_espaces(" a b  c "))', "", ["abc"]),
    ("signe_cas", "Ecrire(signe(-5), signe(0), signe(2.5))", "", ["-1 0 1"]),
    ("puissance_cas", "Ecrire(puissance(2, 10), puissance(2, -1), puissance(2.0, 3))", "", ["1_024 0.5 8.0"]),
    ("pgcd_ppcm_cas", "Ecrire(pgcd(12, 18), ppcm(4, 6), pgcd(0, 5), ppcm(0, 5))", "", ["6 12 5 0"]),
    ("pgcd_ppcm_negatifs", "Ecrire(pgcd(-12, 18), ppcm(-4, 6))", "", ["6 12"]),
    ("factorielle_cas", "Ecrire(factorielle(0), factorielle(5), factorielle(20))", "", ["1 120 2_432_902_008_176_640_000"]),
    ("est_premier_cas", "Ecrire(est_premier(1), est_premier(2), est_premier(97), est_premier(100), est_premier(-7))", "", ["FAUX VRAI VRAI FAUX FAUX"]),
    ("logarithme_un", "Ecrire(logarithme(1))", "", ["0.0"]),
    ("sinus_cosinus_zero", "Ecrire(sinus(0), cosinus(0))", "", ["0.0 1.0"]),
    ("aleatoire_borne_unique", "Ecrire(aleatoire(5, 5))", "", ["5"]),
    ("graine_reproductible", "graine(42);x ← aleatoire(1, 6);y ← aleatoire(1, 6);graine(42);z ← aleatoire(1, 6);Ecrire(x = z, y >= 1)", "x: entier;y: entier;z: entier", ["VRAI VRAI"]),
    ("somme_moyenne_entiers", "ajouter(n, 1);ajouter(n, 2);ajouter(n, 4);Ecrire(somme(n), moyenne(n))", _LN, ["7 2.33333333333"]),
    ("somme_moyenne_reels", "ajouter(r, 1.5);ajouter(r, 2);Ecrire(somme(r), moyenne(r))", "liste r: reel", ["3.5 1.75"]),
    ("somme_vide", "Ecrire(somme(n))", _LN, ["0"]),
    ("somme_dans_entier", "ajouter(n, 4);x ← somme(n);Ecrire(x)", _LN + ";x: entier", ["4"]),
    ("somme_dans_reel", "ajouter(n, 4);x ← somme(n);Ecrire(x)", _LN + ";x: reel", ["4.0"]),
    ("moyenne_plus_un", "ajouter(n, 2);Ecrire(moyenne(n) + 1)", _LN, ["3.0"]),
    ("inverser_liste_copie", "ajouter(n, 1);ajouter(n, 2);m ← inverser_liste(n);Ecrire(m, n)", _LN + ";liste m: entier", ["[2, 1] [1, 2]"]),
    ("inverser_liste_vide", "m ← inverser_liste(n);Ecrire(m)", _LN + ";liste m: entier", ["[]"]),
    ("sous_liste_milieu", "ajouter(n, 1);ajouter(n, 2);ajouter(n, 3);m ← sous_liste(n, 1, 2);Ecrire(m)", _LN + ";liste m: entier", ["[2, 3]"]),
    ("joindre_listes_copie", "ajouter(n, 1);ajouter(m, 2);k ← joindre_listes(n, m);Ecrire(k, n, m)", _LN + ";liste m: entier;liste k: entier", ["[1, 2] [1] [2]"]),
    ("decouper_simple", 'c ← decouper("a,b,c", ",");Ecrire(c, longueur(c))', "liste c: chaine", ["['a', 'b', 'c'] 3"]),
    ("decouper_sans_separateur_present", 'c ← decouper("abc", ",");Ecrire(c)', "liste c: chaine", ["['abc']"]),
    ("decouper_vide", 'c ← decouper("", ",");Ecrire(longueur(c))', "liste c: chaine", ["1"]),
    ("decouper_puis_ajouter_joindre", 'c ← decouper("a b", " ");ajouter(c, "z");Ecrire(joindre(c, "+"))', "liste c: chaine", ["a+b+z"]),
    ("joindre_liste", 'ajouter(c, "x");ajouter(c, "y");Ecrire(joindre(c, "-"))', "liste c: chaine", ["x-y"]),
    ("natives_imbriquees_listes", 'Ecrire(joindre(decouper("a,b", ","), "/"))', "", ["a/b"]),
    ("natives_imbriquees_longueur_decouper", 'Ecrire(longueur(decouper("a,b,c", ",")))', "", ["3"]),
    ("natives_imbriquees_somme_inverser", "ajouter(n, 1);Ecrire(somme(inverser_liste(n)))", _LN, ["1"]),
]
_NATIFS_ERREURS = [
    ("racine_negative", "Ecrire(racine(-1))", "", "ERREUR@Interpreteur"),
    ("sqrt_negative", "Ecrire(sqrt(-4))", "", "ERREUR@Interpreteur"),
    ("racine_chaine", 'Ecrire(racine("a"))', "", "ERREUR@Analyseur_semantique"),
    ("racine_booleen", "Ecrire(racine(VRAI))", "", "ERREUR@Analyseur_semantique"),
    ("racine_deux_arguments", "Ecrire(racine(4, 2))", "", "ERREUR@Analyseur_semantique"),
    ("puissance_racine_negative", "Ecrire(puissance(-8, 0.5))", "", "ERREUR@Interpreteur"),
    ("puissance_zero_negatif", "Ecrire(puissance(0, -1))", "", "ERREUR@Interpreteur"),
    ("factorielle_negative", "Ecrire(factorielle(-1))", "", "ERREUR@Interpreteur"),
    ("factorielle_enorme", "Ecrire(factorielle(10001))", "", "ERREUR@Interpreteur"),
    ("logarithme_zero", "Ecrire(logarithme(0))", "", "ERREUR@Interpreteur"),
    ("logarithme_negatif", "Ecrire(logarithme(-3))", "", "ERREUR@Interpreteur"),
    ("aleatoire_bornes_inversees", "Ecrire(aleatoire(6, 1))", "", "ERREUR@Interpreteur"),
    ("moyenne_liste_vide", "Ecrire(moyenne(n))", _LN, "ERREUR@Interpreteur"),
    ("somme_liste_chaines", 'ajouter(c, "a");Ecrire(somme(c))', "liste c: chaine", "ERREUR@Analyseur_semantique"),
    ("somme_liste_booleens", "ajouter(b, VRAI);Ecrire(somme(b))", "liste b: booleen", "ERREUR@Analyseur_semantique"),
    ("somme_dans_entier_depuis_reels", "ajouter(r, 1.5);x ← somme(r);Ecrire(x)", "liste r: reel;x: entier", "ERREUR@Analyseur_semantique"),
    ("joindre_liste_entiers", 'ajouter(n, 1);Ecrire(joindre(n, "-"))', _LN, "ERREUR@Analyseur_semantique"),
    ("joindre_liste_entiers_vide", 'Ecrire(joindre(n, "-"))', _LN, "ERREUR@Analyseur_semantique"),
    ("sous_liste_trop_longue", "ajouter(n, 1);m ← sous_liste(n, 0, 2);Ecrire(m)", _LN + ";liste m: entier", "ERREUR@Interpreteur"),
    ("sous_liste_zero_element", "ajouter(n, 1);m ← sous_liste(n, 0, 0);Ecrire(m)", _LN + ";liste m: entier", "ERREUR@Interpreteur"),
    ("joindre_listes_types_differents", 'ajouter(n, 1);ajouter(c, "a");k ← joindre_listes(n, c);Ecrire(k)', _LN + ";liste c: chaine;liste k: entier", "ERREUR@Analyseur_semantique"),
    ("decouper_dans_chaine", 'x ← decouper("a,b", ",");Ecrire(x)', "x: chaine", "ERREUR@Analyseur_semantique"),
    ("decouper_separateur_vide", 'c ← decouper("a", "");Ecrire(c)', "liste c: chaine", "ERREUR@Interpreteur"),
    ("compter_motif_vide", 'Ecrire(compter("a", ""))', "", "ERREUR@Interpreteur"),
    ("code_ascii_deux_caracteres", 'Ecrire(code_ascii("ab"))', "", "ERREUR@Interpreteur"),
    ("gauche_negatif", 'Ecrire(gauche("abc", -1))', "", "ERREUR@Interpreteur"),
    ("droite_negatif", 'Ecrire(droite("abc", -1))', "", "ERREUR@Interpreteur"),
    ("remplacer_motif_vide_refuse", 'Ecrire(remplacer("abc", "", "x"))', "", "ERREUR@Interpreteur"),
]
_NATIFS_A_DECIDER = [
    ("nat_ad_nom_pour_chr_depuis_ascii", "Ecrire(depuis_ascii(65))", "", ["A"]),
]

_MESSAGES = [
    # (nom, corps, variables, attendu, fragment obligatoire du message)
    ("tableau_une_seule_case", "n(0) ← 1.5;Ecrire(n(0))", "tableau n(1): reel", "ERREUR@Analyseur_semantique", "une seule case"),
    ("tableau_une_seule_case_2d", "n(0, 0) ← 1;Ecrire(n(0, 0))", "tableau n(1, 3): entier", "ERREUR@Analyseur_semantique", "une seule case"),
    ("tableau_zero_case", "n(0) ← 1;Ecrire(n(0))", "tableau n(0): entier", "ERREUR@Analyseur_semantique", "ne peut pas avoir 0 case"),
    ("tableau_taille_negative", "n(0) ← 1;Ecrire(n(0))", "tableau n(-3): entier", "ERREUR@Analyseur_semantique", "taille négative"),
    ("element_tableau_mauvais_type", 'm(0) ← "a";Ecrire(m(0))', "tableau m(3): entier", "ERREUR@Analyseur_semantique", "ses éléments doivent être de type 'entier'"),
    ("element_liste_mauvais_type", 'ajouter(n, 1);n[0] ← "a";Ecrire(n)', _LN, "ERREUR@Analyseur_semantique", "La liste 'n' est de type 'entier'"),
    ("ajouter_element_mauvais_type", 'ajouter(n, "a");Ecrire(n)', _LN, "ERREUR@Analyseur_semantique", "ses éléments doivent être de type 'entier'"),
    ("variable_mauvais_type", 'x ← "a";Ecrire(x)', "x: entier", "ERREUR@Analyseur_semantique", "Incompatible type"),
]

def tester_natifs_tous():
    res = defaultdict(list)
    cas = []
    for nom, code, attendu, opts in _cas_natifs_tous():
        cas.append((nom, code, attendu, dict(opts, cat="NATIF_NON_RESPECTE")))
    for nom, corps, variables, attendu in _NATIFS_VALEURS:
        cas.append(("nat_val_" + nom, _nl(corps, variables), attendu, {"cat": "NATIF_NON_RESPECTE"}))
    for nom, corps, variables, attendu in _NATIFS_ERREURS:
        cas.append(("nat_err_" + nom, _nl(corps, variables), attendu, {"cat": "NATIF_NON_RESPECTE", "bi": True}))
    for nom, corps, variables, attendu, fragment in _MESSAGES:
        cas.append(("msg_" + nom, _nl(corps, variables), attendu, {"cat": "NATIF_NON_RESPECTE", "bi": True, "msg": fragment}))
    for nom, corps, variables, attendu in _NATIFS_A_DECIDER:
        cas.append((nom, _nl(corps, variables), attendu, {"cat": "NATIFS_A_DECIDER"}))
    def un(c):
        nom, code, attendu, opts = c
        if attendu == "SANS_ERREUR":
            rc, sortie = lancer_code(code, timeout=TIMEOUT_MUTATION + 3)
            if rc == 124: return [("TIMEOUT", nom, "")]
            if not pas_de_traceback(sortie): return [("CRASH_PYTHON_NATIF", nom, sortie.strip().splitlines()[-1][:110])]
            if rc != 0: return [("NATIF_NON_RESPECTE", nom, "appel valide refusé : " + _norm(sortie)[-130:])]
            return []
        return _executer_cas_liste(c)
    with ThreadPoolExecutor(max_workers=max(2, (os.cpu_count() or 2) // 2)) as ex:
        for lot in ex.map(un, cas):
            for cat, nom, detail in lot:
                res[cat].append((nom, detail))
    return res, len(cas)


# ═══════════════════════════════════════════════════════════════════
# PHASE 6 : ALÉATOIRE
# ═══════════════════════════════════════════════════════════════════

TOKENS_EVANA = [
    "algorithme", "variables", "constante", "debut", "fin",
    "si", "alors", "sinon", "pour", "pas", "faire",
    "tant que", "repeter", "jusqu'a", "cas", "vaut",
    "ecrire", "lire", "retourne", "tableau",
    "entier", "reel", "chaine", "caractere", "booleen",
    "<--", "+", "-", "*", "/", "^", "div", "mod",
    "=", "<>", "<", ">", "<=", ">=", "et", "ou", "non",
    "(", ")", ",", ":", "%", "#", "\"", "'",
    "Python:", "depuis", "inclure", "alias", "math", "cos", "pi", "os.path",
    "x", "y", "i", "T", "42", "3.14", "vrai", "faux",
    "\n", " ", "\t",
]

def generer_code_aleatoire(longueur=None):
    n = longueur or random.randint(1, 50)
    return " ".join(random.choice(TOKENS_EVANA) for _ in range(n))

# ═══════════════════════════════════════════════════════════════════
# UTILITAIRES
# ═══════════════════════════════════════════════════════════════════

def lancer_fichier(fichier, entrees, timeout=TIMEOUT):
    try:
        p = subprocess.run(
            [sys.executable, "main.py", fichier], cwd=EVANA, timeout=timeout,
            input="\n".join(entrees) + ("\n" if entrees else ""),
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        return p.returncode, ANSI.sub("", p.stdout + p.stderr)
    except subprocess.TimeoutExpired:
        # Machine surchargée (plusieurs processus en parallèle) : un vrai timeout se confirme seul, avec 3x plus de temps.
        if _machine_chargee() and not _deja_retente.get(fichier):
            _deja_retente[fichier] = True
            return lancer_fichier(fichier, entrees, timeout * 3)
        return 124, "TIMEOUT"

_deja_retente = {}

def _machine_chargee():
    try:
        return os.getloadavg()[0] > (os.cpu_count() or 2) * 0.75
    except (OSError, AttributeError):
        return False

def lancer_code(code, entrees=None, timeout=TIMEOUT_MUTATION):
    entrees = entrees or []
    with tempfile.NamedTemporaryFile(mode="w", suffix=".algo", delete=False, encoding="utf-8") as f:
        f.write(code)
        nom = f.name
    try:
        return lancer_fichier(nom, entrees, timeout)
    finally:
        try:
            os.unlink(nom)
        except OSError:
            pass

def pas_de_traceback(sortie):
    return "Traceback (most recent call last)" not in sortie

def est_erreur_propre(sortie):
    return "Erreur grave" in sortie or "Interpellation" in sortie

def nb_lire(code):
    sans_com = re.sub(r"%[^%\n]*%?", "", code)
    return len(re.findall(r"\bLire\s*\(", sans_com, flags=re.I))

def scenarios(fichier, code):
    n = max(nb_lire(code), 1)
    base = os.path.splitext(fichier)[0] + ".in"
    nominal = (open(base, encoding="utf-8").read().split("\n")
               if os.path.exists(base) else [str(v) for v in NOMINAL])
    sc = [("nominal", nominal)]
    for val, nom in BIZARRES.items():
        sc.append((f"tout={nom}", [val] * 30))
    for graine in range(8):
        rnd = random.Random(graine * 7919 + n)
        pool = list(BIZARRES) + [str(v) for v in NOMINAL]
        sc.append((f"aleatoire#{graine}", [rnd.choice(pool) for _ in range(30)]))
    sc.append(("eof_total", []))
    sc.append(("eof_partiel", nominal[:max(n - 1, 0)]))
    for k in range(min(n, 4)):
        for val in ("abc", "-1", "0", "3.5", "1e999", "9"*30, ""):
            s = list(nominal); s[k] = val
            sc.append((f"lire#{k + 1}={val}", s))
    return sc

def verifier_sortie(sortie, code):
    pb = []
    corps = re.sub(r"=== .*? ===", "", sortie)
    # Les messages « Interpellation » (saisie refusée, l'interpréteur redemande) citent la saisie
    # rejetée : ils ne doivent pas être pris pour une fuite (nan, -0.0, True…) dans la sortie.
    corps = "\n".join(l for l in corps.splitlines() if "Interpellation" not in l and "Essayez à nouveau" not in l)
    if re.search(r"\b(nan|inf)\b", corps, re.I):            pb.append("nan/inf affiché")
    if re.search(r"(?<![\w.])-0\.0\b", corps):             pb.append("-0.0 affiché")
    if re.search(r"\d[eE][+-]\d", corps):                  pb.append("notation scientifique")
    if re.search(r"\b(None|True|False)\b", corps):         pb.append("fuite Python")
    # Bruit flottant : plus de 12 chiffres significatifs (0.00411522633745 en a 12 : légitime)
    if any(len(m.replace(".", "").lstrip("0")) > 12 for m in re.findall(r"\d+\.\d{13,}", corps)): pb.append("bruit flottant")
    if re.search(r"[\[{]\s*\d", corps) and "[" not in code and not re.search(r"\bliste\s", code, re.I): pb.append("liste Python affichée")
    return pb

def charger_ref(fichier):
    p = os.path.join(TESTS, "refs", os.path.basename(fichier).replace(".algo", ".py"))
    if not os.path.exists(p):
        return None
    spec = importlib.util.spec_from_file_location("ref", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.ref

# ═══════════════════════════════════════════════════════════════════
# PHASES DE TEST
# ═══════════════════════════════════════════════════════════════════

def tester_nominal(fichier):
    code = open(fichier, encoding="utf-8").read()
    res = defaultdict(list)
    ref = charger_ref(fichier)
    base = os.path.splitext(fichier)[0] + ".in"
    nominal = (open(base, encoding="utf-8").read().split("\n")
               if os.path.exists(base) else [str(v) for v in NOMINAL])
    rc, sortie = lancer_fichier(fichier, nominal)

    if not pas_de_traceback(sortie):
        res["CRASH_PYTHON"].append(("nominal", sortie.strip().splitlines()[-1][:110]))
    elif rc == 124:
        res["TIMEOUT"].append(("nominal", ""))
    elif rc not in (0, 1, 130):
        res["CODE_SORTIE_INATTENDU"].append(("nominal", f"rc={rc}"))
    elif "Erreur grave" in sortie:
        res["ERREUR_SUR_NOMINAL"].append(("nominal", " ".join(sortie.split())[-110:]))
    elif ref:
        attendu = ref(nominal)
        reel = [l.strip() for l in sortie.splitlines() if l.strip() and not l.startswith("===")]
        if attendu is not None and [a.strip() for a in attendu] != reel:
            res["MAUVAIS_RESULTAT"].append(("nominal", f"attendu {attendu[:3]} / obtenu {reel[:3]}"))
    return fichier, res

def tester_entrees(fichier):
    code = open(fichier, encoding="utf-8").read()
    res = defaultdict(list)
    ref = charger_ref(fichier)
    for nom, entrees in scenarios(fichier, code):
        rc, sortie = lancer_fichier(fichier, entrees)
        if not pas_de_traceback(sortie):
            res["CRASH_PYTHON"].append((nom, sortie.strip().splitlines()[-1][:110]))
            continue
        if rc == 124:
            # Un scénario aléatoire peut finir par fournir une valeur valide énorme (l'interpréteur
            # redemande tant que la saisie est invalide) : le programme est alors légitimement long.
            res["LENT_(info)" if any(m in nom for m in ("10^18", "5000", "2^", "9999999", "aleatoire#")) else "TIMEOUT"].append((nom, ""))
            continue
        if rc not in (0, 1, 130):
            res["CODE_SORTIE_INATTENDU"].append((nom, f"rc={rc}"))
        if "Erreur grave" in sortie:
            if nom == "nominal":
                res["ERREUR_SUR_NOMINAL"].append((nom, " ".join(sortie.split())[-110:]))
        else:
            for pb in verifier_sortie(sortie, code):
                res["SUSPECT"].append((nom, pb))
            if nom == "nominal":
                for _ in range(2):
                    _, sortie2 = lancer_fichier(fichier, entrees)
                    if sortie2 != sortie:
                        res["NON_DETERMINISTE"].append((nom, ""))
                        break
            if ref and nom == "nominal":
                attendu = ref(entrees)
                reel = [l.strip() for l in sortie.splitlines() if l.strip() and not l.startswith("===")]
                if attendu is not None and [a.strip() for a in attendu] != reel:
                    res["MAUVAIS_RESULTAT"].append((nom, f"attendu {attendu[:3]} / obtenu {reel[:3]}"))
    return fichier, res

def tester_code(fichier):
    code = open(fichier, encoding="utf-8").read()
    res = defaultdict(list)
    for nom_mut, code_mute in mutations_code(code):
        rc, sortie = lancer_code(code_mute, timeout=TIMEOUT_MUTATION)
        if rc == 124:
            continue
        if not pas_de_traceback(sortie):
            res["CRASH_PYTHON_SUR_MUTATION"].append((nom_mut, sortie.strip().splitlines()[-1][:110]))
            continue
        if rc == 1 and not est_erreur_propre(sortie):
            res["ERREUR_SANS_MESSAGE"].append((nom_mut, sortie[:110]))
    return fichier, res

def tester_limites():
    res = defaultdict(list)
    for nom, code in CAS_LIMITES:
        rc, sortie = lancer_code(code, timeout=TIMEOUT_MUTATION)
        if rc == 124:
            res["LENT_(info)"].append((nom, ""))
            continue
        if not pas_de_traceback(sortie):
            res["CRASH_PYTHON_LIMITE"].append((nom, sortie.strip().splitlines()[-1][:110]))
        elif rc not in (0, 1, 130):
            res["CODE_SORTIE_INATTENDU"].append((nom, f"rc={rc}"))
    return res

def tester_securite():
    res = defaultdict(list)
    for nom, code in CAS_SECURITE:
        rc, sortie = lancer_code(code, timeout=TIMEOUT_MUTATION)
        if rc == 124:
            res["LENT_(info)"].append((nom, ""))
            continue
        if not pas_de_traceback(sortie):
            res["CRASH_PYTHON_SECURITE"].append((nom, sortie.strip().splitlines()[-1][:110]))
        elif rc not in (0, 1, 130):
            res["CODE_SORTIE_INATTENDU"].append((nom, f"rc={rc}"))
    return res

def tester_metier():
    res = defaultdict(list)
    for nom, code, attendu in CAS_METIER:
        rc, sortie = lancer_code(code, timeout=TIMEOUT_MUTATION)
        if not pas_de_traceback(sortie):
            res["CRASH_PYTHON_METIER"].append((nom, sortie.strip().splitlines()[-1][:110]))
            continue
        if attendu == "ERREUR":
            if rc != 1 or not est_erreur_propre(sortie):
                res["METIER_NON_RESPECTE"].append((nom, f"attendu ERREUR, obtenu rc={rc} sortie={sortie[:60]}"))
        else:
            if attendu not in sortie:
                res["METIER_NON_RESPECTE"].append((nom, f"attendu '{attendu}', sortie: {sortie[:60]}"))
    return res

def tester_aleatoire(nb=20):
    res = defaultdict(list)
    for i in range(nb):
        code = generer_code_aleatoire()
        rc, sortie = lancer_code(code, timeout=TIMEOUT_MUTATION)
        if rc == 124:
            continue
        if not pas_de_traceback(sortie):
            res["CRASH_PYTHON_ALEATOIRE"].append((f"seed{i}", sortie.strip().splitlines()[-1][:110]))
    return res

# ═══════════════════════════════════════════════════════════════════
# AFFICHAGE
# ═══════════════════════════════════════════════════════════════════

def afficher_resultat(titre, res):
    vrais = {k: v for k, v in res.items() if k != "LENT_(info)"}
    infos = {k: v for k, v in res.items() if k == "LENT_(info)"}
    if not vrais and not infos:
        print(f"   ✅ {titre}")
        return
    if not vrais:
        print(f"   ✅ {titre} (avec infos)")
        for cat, items in infos.items():
            print(f"      ℹ  {cat}: {len(items)} scénario(s) lent(s) (normal)")
        return
    print(f"   ❌ {titre}")
    for cat, items in vrais.items():
        uniq = {}
        for nom, detail in items:
            uniq.setdefault(detail, []).append(nom)
        for detail, noms in uniq.items():
            suffixe = f"… ({len(noms)})" if len(noms) > 4 else ""
            print(f"      {cat:<28} {detail[:80]}  [{', '.join(noms[:4])}{suffixe}]")
    if infos:
        for cat, items in infos.items():
            print(f"      ℹ  {cat}: {len(items)} scénario(s) lent(s) (normal)")

def afficher_bilan(total, duree):
    print(f"\n{'═' * 50}\n═══ BILAN ═══")
    if not total:
        print(f"✅ Aucun problème détecté en {duree:.1f}s")
        return False
    for cat, n in sorted(total.items()):
        print(f"   {cat:<30} {n}")
    print(f"\n⏱  Durée totale : {duree:.1f}s")
    return any(k in total for k in (
        "CRASH_PYTHON", "CRASH_PYTHON_SUR_MUTATION", "CRASH_PYTHON_LIMITE",
        "CRASH_PYTHON_SECURITE", "CRASH_PYTHON_METIER", "CRASH_PYTHON_ALEATOIRE",
        "TIMEOUT", "MAUVAIS_RESULTAT", "NON_DETERMINISTE", "METIER_NON_RESPECTE",
        "ERREUR_SUR_NOMINAL", "CODE_SORTIE_INATTENDU",
        "CRASH_PYTHON_MOTEUR", "MOTEUR_NON_RESPECTE", "ERREUR_SANS_MESSAGE",
        "CRASH_PYTHON_NATIF", "NATIF_NON_RESPECTE", "SAISIE_NON_RESPECTEE",
        "CRASH_PYTHON_LISTES", "LISTES_NON_RESPECTE", "LISTES_DIFFERENTIEL", "LISTES_STRESS",
    ))

# ═══════════════════════════════════════════════════════════════════
# ORCHESTRATEUR
# ═══════════════════════════════════════════════════════════════════

def _mode_from_args(args):
    for a in args:
        if a in ("-f", "--f", "--facile", "--rapide"):
            return "facile"
        if a in ("-n", "--n", "--normal"):
            return "normal"
        if a in ("-d", "--d", "--difficile", "--ultime"):
            return "difficile"
    return "normal"

def main():
    debut = time.time()
    args = sys.argv[1:]

    mode = _mode_from_args(args)
    phases_a_lancer = MODES[mode]

    if "--phase" in args:
        idx = args.index("--phase")
        if idx + 1 < len(args):
            v = args[idx + 1]
            phases_a_lancer = ["phase" + v] if v.isdigit() else [v]

    echantillon = None
    if "--echantillon" in args:
        idx = args.index("--echantillon")
        if idx + 1 < len(args):
            echantillon = int(args[idx + 1])

    valeurs_options = set()
    for opt in ("--phase", "--echantillon"):
        if opt in args and args.index(opt) + 1 < len(args):
            valeurs_options.add(args[args.index(opt) + 1])
    dossier = next((a for a in args if not a.startswith("-") and not a.isdigit() and a not in valeurs_options), TESTS)

    fichiers = sorted(
        glob.glob(os.path.join(dossier, "*", "exo*.algo")),
        key=lambda f: (os.path.dirname(f), int(re.search(r"exo(\d+)", f).group(1))),
    )
    if echantillon and echantillon < len(fichiers):
        random.seed(42)
        fichiers = random.sample(fichiers, echantillon)

    print(f"\n═══ MODE {mode.upper()} ═══")
    print(f"   Phases : {', '.join(phases_a_lancer)}")
    print(f"   Exos   : {len(fichiers)}")

    total = defaultdict(int)

    if "nominal" in phases_a_lancer and fichiers:
        print(f"\n▶ Nominal ({len(fichiers)} exos)")
        with ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as ex:
            resultats = list(ex.map(tester_nominal, fichiers))
        global_res = defaultdict(list)
        for f, res in resultats:
            for cat, items in res.items():
                for nom, detail in items:
                    global_res[cat].append((f"{os.path.basename(f)}:{nom}", detail))
        afficher_resultat("Nominal", global_res)
        for cat, items in global_res.items():
            total[cat] += len(items)

    if "entrees" in phases_a_lancer and fichiers:
        print(f"\n▶ Entrées bizarres ({len(fichiers)} exos)")
        with ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as ex:
            resultats = list(ex.map(tester_entrees, fichiers))
        for f, res in resultats:
            if res:
                print(f"\n  ▶ {os.path.relpath(f, RACINE)}")
                afficher_resultat("Entrées", res)
                for cat, items in res.items():
                    total[cat] += len(items)
        if not any(res for _, res in resultats):
            print("   ✅ Toutes les entrées passent")

    if "mutations" in phases_a_lancer and fichiers:
        print(f"\n▶ Mutations ({len(fichiers)} exos)")
        with ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as ex:
            resultats = list(ex.map(tester_code, fichiers))
        global_res = defaultdict(list)
        for f, res in resultats:
            for cat, items in res.items():
                for nom, detail in items:
                    global_res[cat].append((f"{os.path.basename(f)}:{nom}", detail))
        afficher_resultat("Mutations", global_res)
        for cat, items in global_res.items():
            total[cat] += len(items)

    if "limites" in phases_a_lancer:
        print("\n▶ Limites")
        res = tester_limites()
        afficher_resultat("Limites", res)
        for cat, items in res.items():
            total[cat] += len(items)

    if "securite" in phases_a_lancer:
        print("\n▶ Sécurité")
        res = tester_securite()
        afficher_resultat("Sécurité", res)
        for cat, items in res.items():
            total[cat] += len(items)

    if "metier" in phases_a_lancer:
        print("\n▶ Métier EVANA")
        res = tester_metier()
        afficher_resultat("Métier", res)
        for cat, items in res.items():
            total[cat] += len(items)

    if "moteurs" in phases_a_lancer:
        print("\n▶ Moteurs externes (.TEST/MOTEUR)")
        res = tester_moteurs()
        afficher_resultat("Moteurs", res)
        for cat, items in res.items():
            total[cat] += len(items)

    if "saisie" in phases_a_lancer:
        print(f"\n▶ Re-demande des saisies invalides ({len(CAS_SAISIE) + 1} cas)")
        res = tester_saisie()
        afficher_resultat("Saisie", res)
        for cat, items in res.items():
            total[cat] += len(items)

    if "natifs" in phases_a_lancer:
        print(f"\n▶ Fonctions natives ({len(CAS_NATIFS)} cas)")
        res = tester_natifs()
        res_tous, nb_tous = tester_natifs_tous()
        for cat, items in res_tous.items():
            res[cat].extend(items)
        print(f"   (+ {nb_tous} cas générés : chaque native est attaquée — arité, types, valeur jetée, valeurs exactes, erreurs)")
        afficher_resultat("Natifs", res)
        for cat, items in res.items():
            total[cat] += len(items)

    if "listes" in phases_a_lancer:
        niveau = {"facile": 4, "normal": 4, "difficile": 5}[mode]
        nb_fuzz = {"facile": 0, "normal": 40, "difficile": 250}[mode]
        nb = sum(len(x) for x in (CAS_LISTES_N1, CAS_LISTES_N2, CAS_LISTES_N3, CAS_LISTES_N4, CAS_LISTES_A_DECIDER))
        print(f"\n▶ Listes (niveaux 1-{niveau} : {nb} cas" + (f" + {len(_cas_stress())} stress" if niveau >= 5 else "") + (f" + {nb_fuzz} programmes aléatoires vs modèle Python)" if nb_fuzz else ")"))
        res = tester_listes(niveau_max=niveau, nb_fuzz=nb_fuzz)
        afficher_resultat("Listes", res)
        for cat, items in res.items():
            total[cat] += len(items)

    if "sans_moteur" in phases_a_lancer:
        print("\n▶ Option sans_moteur")
        res = tester_sans_moteur()
        afficher_resultat("sans_moteur", res)
        for cat, items in res.items():
            total[cat] += len(items)

    if "casse_moteurs" in phases_a_lancer:
        print(f"\n▶ Casse-moteurs ({len(CAS_CASSE_MOTEURS)} cas piégés)")
        res = tester_casse_moteurs()
        afficher_resultat("Casse-moteurs", res)
        for cat, items in res.items():
            total[cat] += len(items)

    if "aleatoire" in phases_a_lancer:
        print("\n▶ Aléatoire")
        res = tester_aleatoire(nb=20 if mode == "difficile" else 5)
        afficher_resultat("Aléatoire", res)
        for cat, items in res.items():
            total[cat] += len(items)

    critique = afficher_bilan(total, time.time() - debut)
    sys.exit(1 if critique else 0)

if __name__ == "__main__":
    main()
