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

#FICHIER EXTERNE
from UTILS.erreur import aide_remonter, erreur
from UTILS.utils import sans_accents
from TYPES_CREER.__couleur import *
from TYPES_CREER.__avant_lexer import *
from TYPES_CREER import __config as config_globale
from UTILS.arret import arret as stopper


#IMPORtATION PYTHON
import os
import json
import sys
from pathlib import Path


def verificateur() -> str:

    # Option sans_moteur : acceptée n'importe où, puis retirée des arguments
    options_sans_moteur = complet["sans_moteur"]
    if any(arg in options_sans_moteur for arg in sys.argv[1:]):
        sys.argv[:] = [sys.argv[0]] + [a for a in sys.argv[1:] if a not in options_sans_moteur]
        config_globale.SANS_MOTEURS = True

    if len(sys.argv) < 2:
        erreur(
f"""
Aucun fichier indiqué // No file provided 📁
taper {ROUGE} evana aide{RESET} pour voir les commandes disponibles
"""
        )
    guide: str = sys.argv[1]

    # Commande "evana test" : lance tous les tests depuis n'importe quel dossier
    if guide.lower() in complet["test"] and len(sys.argv) >= 2:
        import subprocess
        script_test = Path(__file__).resolve().parent.parent.parent / "lance_test.py"
        if not script_test.is_file():
            erreur(f"Script de test introuvable : {script_test} // Test script not found 🔍")

        par_defaut: str = "-f"
        if len(sys.argv) > 2:
            finission = sys.argv[2]
            sys.exit(subprocess.call([sys.executable, str(script_test), finission]))
        else:
            sys.exit(subprocess.call([sys.executable, str(script_test), par_defaut]))

    elif guide.lower() in complet["aide"] and len(sys.argv) == 2:
        print(
            f"""
{VERT}evana <nom_du_fichier.algo>{RESET}  --> lancement du programme

{VERT}evana version{RESET}                --> Voir la version du langage

{VERT}evana test{RESET}                   --> TESTS complets

{VERT}evana <nom_du_fichier.algo> ast{RESET}                   --> AST complet

{VERT}evana <nom_du_fichier.algo> token{RESET}                   --> Token complet

{VERT}evana <nom_du_fichier.algo> sans_moteur{RESET}                   --> Bloquer l'utilisation de moteur

{VERT}evana aide{RESET}                   --> Voir toutes les commandes
            """
        )
        stopper()

    elif guide.lower() in complet["version"] and len(sys.argv) == 2:
        print(
            f"{JAUNE}v0.0.0-PreAlpha{RESET}"
        )
        stopper()

    # ✅ Convertit en chemin absolu
    nom = os.path.abspath(guide)

    if not os.path.isfile(nom):
        erreur(f"Le fichier {guide} n'existe pas // File {guide} not found 🔍")

    print(f"\n=== {os.path.basename(guide)} ===\n")

    if len(sys.argv)>2 and sys.argv[2] in complet["ast"]:
        return nom, guide, True, False

    elif len(sys.argv)>2 and sys.argv[2] in complet["token"]:
        return nom, guide, False, True

    return nom, guide, False, False


def charger_code(nom: str) -> str:
    try:
        with open(nom, "r", encoding="utf-8-sig") as f:
            return f.read()
    except UnicodeDecodeError:
        erreur("Le fichier doit être enregistré en UTF-8 // The file must be saved as UTF-8")


def charger_json(nom: str) -> dict:
    with open(nom, "r", encoding="utf-8") as f:
        contenu = json.load(f)
    return contenu


def construire_table(le_json: dict) -> dict[str, tuple[str, str]]:
    # ... (ton code de construction de table reste inchangé)
    normalisation_brute: dict[str, str] = le_json.get("normalisation", {})
    normalisation: dict[str, str] = {
        sans_accents(alias): sans_accents(canonique)
        for alias, canonique in normalisation_brute.items()
    }

    table: dict[str, tuple[str, str]] = {}
    for cle, type_ in (
        ("mots_cles",               "mots_cles"),
        ("operateurs_logiques",     "operateurs_logiques"),
        ("operateurs_arihmetiques", "operateurs_arihmetiques"),
        ("valeur_booleen",          "valeur_booleen"),
    ):
        for mot in le_json[cle]:
            mot_norm = sans_accents(mot)
            canonique = normalisation.get(mot_norm, mot_norm)
            table[mot_norm] = (type_, canonique)

    return table


def main() -> tuple[str, dict]:
    nom, guide, afficher_ast, voir_token = verificateur()
    code_source: str = charger_code(nom)
    
    # ✅ Chemin basé sur l'emplacement du script
    chemin_json = Path(__file__).parent / "langage.json"
    fichier_json: dict = charger_json(chemin_json)

    if code_source.strip() == "":
        erreur(f"{guide} est vide // {nom} is empty 🕳️")

    # ✅ pré-calcul unique
    fichier_json["table_mots"] = construire_table(fichier_json)

    return code_source, fichier_json, afficher_ast, voir_token


if __name__ == "__main__":
    main()
