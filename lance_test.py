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

"""fuzz_exos.py -- casse chaque exercice .algo avec des entrées bizarres + détecte les sorties suspectes.
Usage (depuis la racine du dépôt) :  python3 fuzz_exos.py [dossier_tests]
"""
import os, re, subprocess, sys, glob, importlib.util
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict

RACINE = os.path.dirname(os.path.abspath(__file__))   # fonctionne depuis n'importe quel dossier
EVANA = os.path.join(RACINE, "EVANA")
TESTS = os.path.join(RACINE, ".TEST")
TIMEOUT = 5
ANSI = re.compile(r"\x1b\[[0-9;]*m")
NOMINAL = [6, 3, 8, 2, 5, 4, 7, 9, 1, 10, 12, 3] * 4

BIZARRES = {                      # valeur -> nom du scénario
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
}

def nb_lire(code):
    sans_com = re.sub(r"%[^%\n]*%?", "", code)
    return len(re.findall(r"\bLire\s*\(", sans_com, flags=re.I))

def scenarios(fichier, code):
    n = max(nb_lire(code), 1)
    base = os.path.splitext(fichier)[0] + ".in"
    nominal = open(base, encoding="utf-8").read().split("\n") if os.path.exists(base) else [str(v) for v in NOMINAL]
    sc = [("nominal", nominal)]
    for val, nom in BIZARRES.items():
        sc.append((f"tout={nom}", [val] * 30))
    import random                                     # 8 séquences aléatoires reproductibles (graine fixe)
    for graine in range(8):
        rnd = random.Random(graine * 7919 + n)
        pool = list(BIZARRES) + [str(v) for v in NOMINAL]
        sc.append((f"aleatoire#{graine}", [rnd.choice(pool) for _ in range(30)]))
    sc.append(("eof_total", []))
    sc.append(("eof_partiel", nominal[:max(n - 1, 0)]))
    for k in range(min(n, 4)):                       # une seule saisie piégée à la position k
        for val in ("abc", "-1", "0", "3.5", "1e999", "9"*30, ""):
            s = list(nominal); s[k] = val
            sc.append((f"lire#{k + 1}={val}", s))
    return sc

def lancer(fichier, entrees):
    try:
        p = subprocess.run([sys.executable, "main.py", fichier], cwd=EVANA, timeout=TIMEOUT,
                           input="\n".join(entrees) + ("\n" if entrees else ""),
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        return p.returncode, ANSI.sub("", p.stdout + p.stderr)
    except subprocess.TimeoutExpired:
        return 124, "TIMEOUT"

def verifier_sortie(sortie, code):
    """Invariants : une sortie correcte n'a jamais ces défauts."""
    pb = []
    corps = re.sub(r"=== .*? ===", "", sortie)
    if re.search(r"\b(nan|inf)\b", corps, re.I):            pb.append("nan/inf affiché")
    if re.search(r"(?<![\w.])-0\.0\b", corps):             pb.append("-0.0 affiché")
    if re.search(r"\d[eE][+-]\d", corps):                  pb.append("notation scientifique")
    if re.search(r"\b(None|True|False)\b", corps):         pb.append("fuite Python (None/True/False)")
    if re.search(r"\d+\.\d{13,}", corps):                  pb.append("bruit flottant (0.30000000000000004)")
    if re.search(r"[\[{]\s*\d", corps) and "[" not in code: pb.append("liste Python affichée")
    return pb

def tester(fichier):
    code = open(fichier, encoding="utf-8").read()
    res = defaultdict(list)
    ref = charger_ref(fichier)
    for nom, entrees in scenarios(fichier, code):
        rc, sortie = lancer(fichier, entrees)
        if "Traceback" in sortie:
            res["CRASH_PYTHON"].append((nom, sortie.strip().splitlines()[-1][:110]))
        elif rc == 124:
            # grande valeur saisie = boucle réellement très longue : information, pas un bug
            res["LENT_(info)" if any(m in nom for m in ("10^18", "5000", "2^", "9999999")) else "TIMEOUT"].append((nom, ""))
        elif "Erreur grave" in sortie:
            if nom == "nominal": res["ERREUR_SUR_NOMINAL"].append((nom, " ".join(sortie.split())[-110:]))
        else:
            for pb in verifier_sortie(sortie, code):
                res["SUSPECT"].append((nom, pb))
            if nom == "nominal":                                  # déterminisme
                rc2, sortie2 = lancer(fichier, entrees)
                if sortie2 != sortie: res["NON_DETERMINISTE"].append((nom, ""))
            if ref and nom in ("nominal",):
                attendu = ref(entrees)
                reel = [l.strip() for l in sortie.splitlines() if l.strip() and not l.startswith("===")]
                if attendu is not None and [a.strip() for a in attendu] != reel:
                    res["MAUVAIS_RESULTAT"].append((nom, f"attendu {attendu[:3]} / obtenu {reel[:3]}"))
    return fichier, res

def charger_ref(fichier):
    p = os.path.join(TESTS, "refs", os.path.basename(fichier).replace(".algo", ".py"))
    if not os.path.exists(p): return None
    spec = importlib.util.spec_from_file_location("ref", p); m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m); return m.ref

if __name__ == "__main__":
    dossier = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else TESTS
    fichiers = sorted(glob.glob(os.path.join(dossier, "*", "exo*.algo")),
                      key=lambda f: (os.path.dirname(f), int(re.search(r"exo(\d+)", f).group(1))))
    with ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as ex:
        resultats = list(ex.map(tester, fichiers))
    total = defaultdict(int)
    for f, res in resultats:
        if not res: continue
        print(f"\n▶ {os.path.relpath(f, RACINE)}")
        for cat, items in res.items():
            total[cat] += len(items)
            uniq = {}
            for nom, detail in items: uniq.setdefault(detail, []).append(nom)
            for detail, noms in uniq.items():
                print(f"   {cat:<18} {detail[:100]}   [{', '.join(noms[:4])}{'…' if len(noms) > 4 else ''}]")
    print("\n===== BILAN =====")
    print(f"{len(fichiers)} exercices testés — " + (", ".join(f'{k}: {v}' for k, v in total.items()) or "aucun problème"))
    sys.exit(1 if any(k in total for k in ("CRASH_PYTHON", "TIMEOUT", "MAUVAIS_RESULTAT", "NON_DETERMINISTE")) else 0)
