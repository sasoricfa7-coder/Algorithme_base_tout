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
    python3 lance_test.py -f         # FACILE : les 68 exos nominaux (~30s)
    python3 lance_test.py -n         # NORMAL : entrées + métier (~2min)
    python3 lance_test.py -d         # DIFFICILE : tout (~5min)
    python3 lance_test.py --phase moteurs         # seulement les tests de moteurs externes
    python3 lance_test.py --phase casse_moteurs   # seulement les cas piégés de moteurs
    python3 lance_test.py --phase sans_moteur     # seulement l'option sans_moteur
    python3 lance_test.py --phase natifs          # seulement les fonctions natives (chaînes et maths)
    python3 lance_test.py --phase saisie          # seulement la re-demande des saisies invalides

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
    "facile":    ["nominal", "saisie", "natifs", "moteurs", "sans_moteur"],
    "normal":    ["entrees", "metier", "saisie", "natifs", "moteurs", "casse_moteurs", "sans_moteur"],
    "difficile": ["entrees", "mutations", "limites", "securite", "metier", "saisie", "natifs", "moteurs", "casse_moteurs", "sans_moteur", "aleatoire"],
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

def _n(corps, variables=""):
    """Petit programme EVANA autour de quelques instructions."""
    s = "algorithme a\n"
    if variables:
        s += "variables\n" + "".join(f"\t{v}\n" for v in variables.split(";"))
    s += "debut\n" + "".join(f"\t{c}\n" for c in corps.split(";")) + "fin\n"
    return s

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
    ("remplacer_motif_vide_autorise", _n('Ecrire(remplacer("abc", "", "-"))'), ["-a-b-c-"]),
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
        return 124, "TIMEOUT"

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
    if re.search(r"[\[{]\s*\d", corps) and "[" not in code: pb.append("liste Python affichée")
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

    dossier = next((a for a in args if not a.startswith("-") and not a.isdigit()), TESTS)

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
        afficher_resultat("Natifs", res)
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
