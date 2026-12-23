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
from UTILS.utils import sans_accents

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
            DeclarationListe: self.executer_declaration_liste,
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

    def _type_de(self, valeur):
        """Retourne le type EVANA d'une valeur Python."""
        if isinstance(valeur, bool):
            return "booleen"
        if isinstance(valeur, int):
            return "entier"
        if isinstance(valeur, float):
            return "reel"
        if isinstance(valeur, str):
            return "chaine"
        return None

    def _compatible(self, source, cible, valeur=None):
        """Vérifie si la conversion source → cible est autorisée."""
        if source == cible:
            return True
        if cible == "reel" and source == "entier":
            return True
        if cible == "caractere" and source == "chaine" and isinstance(valeur, str) and len(valeur) == 1:
            return True
        return False

    def exiger_type(self, valeur, type_attendu, ligne):
        """Lève une erreur EVANA si la valeur n'est pas du type attendu."""

        # ✅ Cas spécial : caractere accepte une str de longueur 1
        if type_attendu == "caractere":
            if isinstance(valeur, str) and len(valeur) == 1:
                return
            type_reel = self._type_de(valeur)
            self.gestion_erreur(
                f"Type attendu : 'caractere' (1 caractère), reçu : '{type_reel}'",
                ligne,
            )

        # ✅ Cas spécial : tableaux
        if type_attendu.startswith("tableau") or type_attendu.startswith("liste"):
            if isinstance(valeur, list):
                return
            type_reel = self._type_de(valeur)
            self.gestion_erreur(
                f"Type attendu : '{type_attendu}', reçu : '{type_reel}'",
                ligne,
            )

        type_reel = self._type_de(valeur)
        if type_reel is None:
            self.gestion_erreur(
                f"Type non supporté : {type(valeur).__name__}",
                ligne,
            )
        if not self._compatible(type_reel, type_attendu):
            self.gestion_erreur(
                f"Type attendu : '{type_attendu}', reçu : '{type_reel}'",
                ligne,
            )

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

        from MOTEURS import MOTEURS
        for m in ast.moteurs:
            if m.est_module_entier:
                uniques, _ = MOTEURS[m.moteur].noms_resolus(m.module_original)
                for cle, nom in uniques.items():
                    if cle in ("racine", "sqrt"):
                        continue
                    self.moteurs_noms[cle] = MoteurImport(
                        moteur=m.moteur,
                        module=m.module,
                        nom_externe=nom,
                        nom_evana=cle,
                        parametres=[],
                        retour="inconnu",
                        est_fonction=True,
                        est_module_entier=False,
                        ligne=m.ligne,
                        moteur_original=m.moteur_original,
                        module_original=m.module_original,
                    )
            else:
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

    def texte_valeur(self, valeur) -> str:
        """Texte d'une valeur pour l'affichage ; une liste est affichée élément par élément."""
        if isinstance(valeur, bool):
            return "VRAI" if valeur else "FAUX"
        if isinstance(valeur, (int, float)):
            return self.formater(valeur)
        if isinstance(valeur, list):
            return "[" + ", ".join(repr(v) if isinstance(v, str) else self.texte_valeur(v) for v in valeur) + "]"
        return str(valeur)

    def aide_moi(self, type_):
        match type_:
            case "entier": return 0
            case "reel": return 0.0
            case "chaine": return ""
            case "booleen": return "vrai"
            case "caractere": return ' '
