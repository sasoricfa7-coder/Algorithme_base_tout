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

from UTILS.environnement import Environnement
from UTILS.erreur import erreur
from TYPES_CREER.__parseur import *

class SignalRetour(Exception):
    def __init__(self, valeur):
        self.valeur = valeur
        super().__init__(str(valeur))

class Interpreteur_Base:
    def __init__(self, env_global=None, env_courant=None, fonctions=None, procedures=None, AST=None):
        self.env_global = Environnement() if env_global is None else env_global
        self.env_courant = self.env_global if env_courant is None else env_courant
        self.fonctions: dict[str, Fonction] = fonctions if fonctions is not None else {}
        self.procedures: dict[str, Procedure] = procedures if procedures is not None else {}
        self.tout_type: dict[str, str] = {}
        self.moteurs_noms: dict[str, MoteurImport] = {}

        self._dispatch = {
            DeclarationConstante: self.executer_declaration_constante,
            DeclarationVariable: self.executer_declaration_variable,
            DeclarationTableau: self.executer_declaration_tableau,
            Affectation: self.executer_affectation,
            Ecrire: self.executer_ecrire,
            Lire: self.executer_lire,
            Si: self.executer_si,
            Cas: self.executer_cas,
            Pour: self.executer_pour,
            TantQue: self.executer_tant_que,
            Repeter: self.executer_repeter,
            Retourne: self.executer_retourne,
            AppelInstruction: self.executer_appel_instruction,
        }

        if AST is not None:
            self.interpreter(AST)

    def executer_instruction(self, inst):
        methode = self._dispatch.get(type(inst))
        if methode is None:
            self.gestion_erreur(f"Instruction inconnue : {type(inst).__name__}", inst.ligne)
        methode(inst)

    def gestion_erreur(self, message: str = "", ligne: int = -1, warning: bool=False) -> None:
        erreur(f"Interpreteur → {message}", ligne, warning=warning)

    def interpreter(self, ast: Algorithme) -> None:
        for fonction in ast.fonctions:
            self.fonctions[fonction.nom] = fonction

        for procedure in ast.procedures:
            self.procedures[procedure.nom] = procedure

        for m in ast.moteurs:
            self.moteurs_noms[m.nom_evana] = m
            
        for decl in ast.declarations:
            self.executer_instruction(decl)

        for inst in ast.corps:
            self.executer_instruction(inst)

    def definir(self, nom: str, valeur) -> None:
        if valeur in ("vrai", "faux"):
            valeur = False if valeur == "faux" else True
        self.env_courant.definir(nom, valeur)

    def formater(self, valeur: int | float) -> str:
        if isinstance(valeur, float):
            valeur = float(f"{valeur:.12g}")
            if valeur == 0:
                valeur = 0.0
            elif abs(valeur) >= 1e16:
                return f"{valeur:_.0f}"
            elif abs(valeur) < 1e-4:
                return f"{valeur:.15f}".rstrip("0")
        try:
            return f"{valeur:_}"
        except ValueError:
            self.gestion_erreur("Entier trop grand pour être affiché (plus de 4300 chiffres) // Integer too large to display")

    def aide_moi(self, type_):
        match type_:
            case "entier": return 0
            case "reel": return 0.0
            case "chaine": return ""
            case "booleen": return "vrai"
            case "caractere": return ' '
