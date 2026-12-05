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

from __future__ import annotations
from TYPES_CREER.__parseur import Fonctions_Bases
import math
from UTILS.environnement import Environnement
from UTILS.erreur import erreur
from TYPES_CREER.__parseur import (
    Algorithme, Fonction, Procedure, DeclarationVariable, DeclarationConstante,
    DeclarationTableau, Affectation, Ecrire, Lire, Si, Cas, Pour, TantQue, Repeter,
    Retourne, AppelInstruction, Nombre, ChaineCaractere, Caractere, Booleen,
    Identifiant, OperationBinaire, OperationUnaire, AppelFonction, Indexation,
    Instruction
)

class SignalRetour(Exception):
    def __init__(self, valeur):
        self.valeur = valeur
        super().__init__(str(valeur))

#@dataclass
class Interpreteur:
    def __init__(self, env_global=None, env_courant=None, fonctions={}, procedures={}, AST=None):
        self.env_global = Environnement() if env_global is None else env_global
        self.env_courant = self.env_global if env_courant is None else env_courant
        self.fonctions: dict[str, Fonction] = fonctions
        self.procedures: dict[str, Procedure] = procedures  
        self.tout_type: dict[str, str] = {}
        if AST is not None:
            self.interpreter(AST)
        

    def gestion_erreur(self, message: str = "", ligne: int = -1) -> None:
        erreur(f"Interpreteur → {message}", ligne)

    def interpreter(self, ast: Algorithme) -> None:
        for fonction in ast.fonctions:
            self.fonctions[fonction.nom] = fonction

        for procedure in ast.procedures:
            self.procedures[procedure.nom] = procedure

        for decl in ast.declarations:
            self.executer_instruction(decl)

        for inst in ast.corps:
            self.executer_instruction(inst)

    def definir(self, nom: str, valeur) -> None:
        if valeur in ("vrai", "faux"):
            valeur = False if valeur=="faux" else True
        self.env_courant.definir(nom, valeur)

    def formater(self, valeur: int | float) -> str:
        if isinstance(valeur, float):
            valeur = float(f"{valeur:.12g}")   # 1.7999999999999998 -> 1.8
            if valeur == 0:
                valeur = 0.0                   # évite -0.0
            elif abs(valeur) >= 1e16:
                return f"{valeur:_.0f}"        # 1e+18 -> 1_000_000_000_000_000_000
            elif abs(valeur) < 1e-4:
                return f"{valeur:.15f}".rstrip("0")   # 2.5e-07 -> 0.00000025
        try:
            return f"{valeur:_}"
        except ValueError:                     # entier de plus de 4300 chiffres
            self.gestion_erreur("Entier trop grand pour être affiché (plus de 4300 chiffres) // Integer too large to display")

    def lire_tableau(self, tableau: list, indices: list[int], ligne: int = -1):
        if len(indices) == 1:
            self.verifier_bornes(tableau, indices[0], len(tableau), ligne)
            return tableau[indices[0]]
        elif len(indices) == 2:
            self.verifier_bornes(tableau, indices[0], len(tableau), ligne)
            sous_tableau = tableau[indices[0]]
            self.verifier_bornes(sous_tableau, indices[1], len(sous_tableau), ligne)
            return sous_tableau[indices[1]]
        else:
            self.gestion_erreur(f"Tableau : {len(indices)} dimension(s) non supportée(s) (max 2)", ligne)
    
    def ecrire_tableau(self, tableau: list, indices: list[int], valeur, ligne: int = -1) -> None:
        if len(indices) == 1:
            self.verifier_bornes(tableau, indices[0], len(tableau), ligne)
            tableau[indices[0]] = valeur
        elif len(indices) == 2:
            self.verifier_bornes(tableau, indices[0], len(tableau), ligne)
            sous_tableau = tableau[indices[0]]
            self.verifier_bornes(sous_tableau, indices[1], len(sous_tableau), ligne)
            sous_tableau[indices[1]] = valeur
        else:
            self.gestion_erreur(f"Tableau : {len(indices)} dimension(s) non supportée(s) (max 2)", ligne)
    
    def verifier_bornes(self, tableau: list, indice: int, taille: int, ligne: int = -1) -> None:
        if indice < 0 or indice >= taille:
            self.gestion_erreur(f"Indice {indice} hors bornes à l'exécution (taille : {taille})", ligne)

    def ecrire(self, inst) -> None:
        for arg in inst.arguments:
            valeur = self.evaluer_expression(arg)
            if isinstance(valeur, bool):
                valeur = "FAUX" if valeur is False else "VRAI"
            elif isinstance(valeur, (int, float)):
                valeur = self.formater(valeur)

            print(valeur, end=" ")
        print()

    def copie_profonde(self, tableau: list) -> list:
        """Copie profonde d'un tableau 1D ou 2D."""
        if tableau and isinstance(tableau[0], list):
            return [ligne.copy() for ligne in tableau]  # 2D
        return tableau.copy()  # 1D

    def evaluer_expression(self, un_cas):
        if isinstance(un_cas, (Nombre, ChaineCaractere, Caractere, Booleen)):
            if isinstance(un_cas, Booleen):
                return False if un_cas.valeur == "faux" or un_cas.valeur is False else True
            return un_cas.valeur

        if isinstance(un_cas, Identifiant):
            return self.env_courant.obtenir(un_cas.nom, un_cas.ligne)

        if isinstance(un_cas, OperationBinaire):
            gauche = self.evaluer_expression(un_cas.gauche)
            droite = self.evaluer_expression(un_cas.droite)
            return self.operation_binaire(gauche, droite, un_cas.operateur, un_cas.ligne)

        if isinstance(un_cas, OperationUnaire):
            operande = self.evaluer_expression(un_cas.operande)
            if un_cas.operateur == "-":
                return -operande
            elif un_cas.operateur == "+":
                return operande
            elif un_cas.operateur == "non":
                return not operande
            return not operande

        if isinstance(un_cas, AppelFonction):
            if un_cas.nom in ("racine", "sqrt"): # C'est exprès
                valeur = self.evaluer_expression(un_cas.arguments[0])
                if not isinstance(valeur, (int, float)):
                    self.gestion_erreur("L'argument de 'racine' doit être un nombre.", un_cas.ligne)
                if valeur < 0:
                    self.gestion_erreur("Impossible de calculer la racine carrée d'un nombre négatif.", un_cas.ligne)
                import math
                return math.sqrt(valeur)

            if un_cas.nom in Fonctions_Bases:
                valeur = self.evaluer_expression(un_cas.arguments[0])
                try:
                    match (un_cas.nom):
                        case "entier": valeur_retour = int(valeur)
                        case "reel": valeur_retour = float(valeur)
                        case "chaine": valeur_retour = str(valeur)
                        case _: self.gestion_erreur(
                            f"{un_cas.nom} : convertion non pris en charge",
                            un_cas.ligne,
                        )

                    return valeur_retour
                except:
                    self.gestion_erreur(
                        f"Impossible de convertir {valeur} en {un_cas.nom}",
                        un_cas.ligne,
                    )

            if un_cas.nom not in self.fonctions:
                try:
                    tableau = self.env_courant.obtenir(un_cas.nom, un_cas.ligne)
                except:
                    self.gestion_erreur(f"'{un_cas.nom}' n'est ni une fonction ni un tableau", un_cas.ligne)

                if not isinstance(tableau, list):
                    self.gestion_erreur(f"La variable '{un_cas.nom}' n'est pas un tableau. Impossible d'utiliser des parenthèses.", un_cas.ligne)
            
                indices = [self.evaluer_expression(arg) for arg in un_cas.arguments]
                return self.lire_tableau(tableau, indices, un_cas.ligne)

            noeud: Fonction = self.fonctions[un_cas.nom]
            arguments = []
            valeur_retour = ""
            for arg in un_cas.arguments:
                arguments.append(self.evaluer_expression(arg))
            ancien_env = self.env_courant
            env_fonction = Environnement(parent=None)
            self.env_courant = env_fonction

            for parametre, arg in zip(noeud.parametres, arguments):
                if parametre.est_tableau and isinstance(arg, list):
                    arg = self.copie_profonde(arg)
                # ✅ Promotion entier → reel à l'entrée de la fonction
                if parametre.type == "reel" and isinstance(arg, int) and not isinstance(arg, bool):
                    arg = float(arg)
                self.env_courant.definir(parametre.nom, arg)

            for decl in noeud.declarations:
                self.executer_instruction(decl)

            try:
                for inst in noeud.corps:
                    self.executer_instruction(inst)
            except SignalRetour as e:
                valeur_retour = e.valeur
                if noeud.type_retour == "reel" and isinstance(valeur_retour, int) and not isinstance(valeur_retour, bool):
                    valeur_retour = float(valeur_retour)

            self.env_courant = ancien_env
            return valeur_retour

        if isinstance(un_cas, Indexation):
            tableau = self.env_courant.obtenir(un_cas.nom, un_cas.ligne)

            if not isinstance(tableau, list):
                self.gestion_erreur(f"La variable '{un_cas.nom}' n'est pas un tableau, impossible d'utiliser des paranthèses.", un_cas.ligne)
            indices = [self.evaluer_expression(idx) for idx in un_cas.indices]
            for idx in indices:
                if not isinstance(idx, int):
                    self.gestion_erreur(f"{un_cas.nom} : les indices d'un tableau doivent toujours être des entiers.", un_cas.ligne)
            return self.lire_tableau(tableau, indices, un_cas.ligne)

        else:
            self.gestion_erreur("Cas inconnu", un_cas.ligne)

    def verifie_zero(self, droite, ligne: int = -1) -> None:
        if droite == 0 or droite == 0.0:
            self.gestion_erreur("Division par zéro détectée à l'exécution", ligne)

    def diviser_entier(self, gauche, droite):
        """Division entière par troncature vers zéro."""
        quotient = abs(gauche) // abs(droite)
        return int(quotient) if (gauche >= 0) == (droite > 0) else -int(quotient)

    def operation_binaire(self, gauche, droite, operateur, ligne: int = -1):
        match operateur:
            case "+": resultat = gauche + droite
            case "-": resultat = gauche - droite
            case "*": resultat = gauche * droite
            case "/": 
                self.verifie_zero(droite, ligne)
                try:
                    resultat = gauche / droite
                except OverflowError:
                    self.gestion_erreur(
                        "Résultat de la division trop grand pour être représenté en réel // Division result too large for a real",
                        ligne,
                    )
            case "^":
                if gauche < 0 and isinstance(droite, float) and not droite.is_integer():
                    self.gestion_erreur("Puissance impossible : base négative avec un exposant non entier // Negative base with a non-integer exponent", ligne)
                if gauche == 0 and droite < 0:
                    self.gestion_erreur("Division par zéro détectée à l'exécution (0 puissance négative) // Division by zero (0 to a negative power)", ligne)
                if isinstance(gauche, int) and isinstance(droite, int) and abs(gauche) > 1 and droite > 20_000:
                    self.gestion_erreur("Résultat de la puissance trop grand // Power result too large", ligne)
                try:
                    resultat = gauche ** droite
                except OverflowError:
                    self.gestion_erreur("Résultat trop grand pour être représenté // Result too large to represent", ligne)

            case "div":
                self.verifie_zero(droite, ligne)
                resultat = self.diviser_entier(gauche, droite)
            case "mod":
                self.verifie_zero(droite, ligne)
                resultat = gauche - droite * self.diviser_entier(gauche, droite)

            case "=": resultat = gauche == droite
            case "<": resultat = gauche < droite
            case "<=": resultat = gauche <= droite
            case ">": resultat = gauche > droite
            case ">=": resultat = gauche >= droite
            case "<>": resultat = gauche != droite
            case "et": resultat = gauche and droite
            case "ou": resultat = gauche or droite
        return resultat

    def tableau_trop_grand(self, nom: str, nbr_case: int, ligne: int) -> None:
        if isinstance(nbr_case, bool) or not isinstance(nbr_case, int) or nbr_case <= 0:
            self.gestion_erreur(f"La dimension du tableau '{nom}' doit être un entier strictement positif // Array dimension must be a positive integer", ligne)

        if nbr_case > 10_000_000 :
            self.gestion_erreur(f"Le tableau '{nom}' est trop grand (maximum 10 000 000 cases) // Array too large", ligne)

    def executer_instruction(self, inst: Instruction) -> None:
        def aide_moi(type):
            match type:
                case "entier": valeur = 0
                case "reel": valeur = 0.0
                case "chaine": valeur = ""
                case "booleen": valeur = "vrai"
                case "caractere": valeur = ' '
            return valeur

        if isinstance(inst, DeclarationConstante):
            self.tout_type[inst.nom] = inst.type
            self.env_courant.definir(inst.nom, self.evaluer_expression(inst.valeur))

        elif isinstance(inst, DeclarationVariable):
            self.tout_type[inst.nom] = inst.type
            self.env_courant.definir(inst.nom, aide_moi(inst.type))

        elif isinstance(inst, DeclarationTableau):
            self.tout_type[inst.nom] = inst.type
            if inst.type is None:
                # Tableau constant : liste plate 1D
                tableau = [self.evaluer_expression(el) for el in inst.valeurs_initiales]
            else:
                valeur = aide_moi(inst.type)
                if len(inst.dimensions) == 1:
                    dim1 = self.evaluer_expression(inst.dimensions[0])
                    self.tableau_trop_grand(inst.nom, dim1, inst.ligne)
                    tableau = [valeur for _ in range(dim1)]
                elif len(inst.dimensions) == 2:
                    dim1 = self.evaluer_expression(inst.dimensions[0])
                    dim2 = self.evaluer_expression(inst.dimensions[1])

                    self.tableau_trop_grand(inst.nom, dim1, inst.ligne)
                    self.tableau_trop_grand(inst.nom, dim2, inst.ligne)
                    self.tableau_trop_grand(inst.nom, dim1*dim2, inst.ligne)

                    tableau = [[valeur for _ in range(dim2)] for _ in range(dim1)]
                else:
                    self.gestion_erreur("Tableaux de plus de 2 dimensions non supportés", inst.ligne)
            self.env_courant.definir(inst.nom, tableau)
                
        elif isinstance(inst, Affectation):
            valeur = self.evaluer_expression(inst.valeur)
            nom = inst.cible.nom

            if self.tout_type.get(nom) == "reel" and isinstance(valeur, int):
                valeur = float(valeur)
            
            # ✅ Compatibilité Hassan El Bahi : "a" (chaine de 1) affecté à un caractere
            if isinstance(inst.valeur, ChaineCaractere) and len(inst.valeur.valeur) == 1:
                # On garde la valeur telle quelle (c'est déjà une string de 1)
                # La conversion est naturelle en Python
                pass
            
            if isinstance(inst.cible, Identifiant):
                self.env_courant.modifier(nom, valeur, inst.ligne)
            else:
                tableau = self.env_courant.obtenir(nom, inst.ligne)
                indices = [self.evaluer_expression(idx) for idx in inst.cible.indices]
                self.ecrire_tableau(tableau, indices, valeur, inst.ligne)

        elif isinstance(inst, Ecrire): 
            self.ecrire(inst)

        elif isinstance(inst, Lire):
            for cible in inst.cibles:
                nom = cible.nom
                saisie = input()
                
                match self.tout_type[nom]:

                    case "entier":

                        if not saisie.isascii():
                            self.gestion_erreur(f"{nom} : un nombre ne doit contenir que des chiffres ASCII (reçu : '{saisie}') // A number must contain ASCII digits only", inst.ligne)
                        try:
                            saisie = int(saisie)
                        except ValueError:
                            self.gestion_erreur(f"{nom} est un entier et ne peut pas recevoir '{saisie}'", inst.ligne)

                    case "reel":

                        if not saisie.isascii():
                            self.gestion_erreur(f"{nom} : un nombre ne doit contenir que des chiffres ASCII (reçu : '{saisie}') // A number must contain ASCII digits only", inst.ligne)

                        try:
                            saisie = float(saisie)
                        except ValueError:
                            self.gestion_erreur(f"{nom} est un réel et ne peut pas recevoir '{saisie}'", inst.ligne)

                        if not math.isfinite(saisie):
                            self.gestion_erreur(f"{nom} est un réel et ne peut pas recevoir 'nan' ou 'inf'", inst.ligne)

                    case "booleen":
                        self.gestion_erreur("On ne peut pas affecter un contenu à un booléen: non pris en charge dans le langage EVA", inst.ligne)
                    case "caractere":
                        if len(saisie) != 1:
                            self.gestion_erreur(f"{nom} est un caractère et doit recevoir qu'un seul élément", inst.ligne)
        
                if isinstance(cible, Identifiant):
                    self.env_courant.modifier(nom, saisie, inst.ligne)
                else:
                    tableau = self.env_courant.obtenir(nom, inst.ligne)
                    indices = [self.evaluer_expression(idx) for idx in cible.indices]
                    self.ecrire_tableau(tableau, indices, saisie, inst.ligne)

        elif isinstance(inst, Si):
            condition = self.evaluer_expression(inst.condition)
            if condition:
                for sub_inst in inst.alors:
                    self.executer_instruction(sub_inst)
            elif inst.sinon:
                for sub_inst in inst.sinon:
                    self.executer_instruction(sub_inst)

        elif isinstance(inst, Cas):
            valeur_cible = self.evaluer_expression(inst.expression)
            
            # Récupération du type EVA de la cible (via tout_type ou le type du nœud)
            type_cible = None
            if isinstance(inst.expression, Identifiant):
                type_cible = self.tout_type.get(inst.expression.nom)
        
            trouve = False
            for branche in inst.branches:
                valeur_branche = self.evaluer_expression(branche.valeur)
                
                # Vérification optionnelle de sécurité à l'exécution
                if type_cible == "caractere" and not isinstance(branche.valeur, Caractere):
                    self.gestion_erreur("Incompatibilité de type à l'exécution : la branche doit être un caractère entre simples quotes ' '.", inst.ligne)
        
                if valeur_cible == valeur_branche:
                    trouve = True
                    for sub_inst in branche.instructions:
                        self.executer_instruction(sub_inst)
                    break
        
            if not trouve and inst.sinon:
                for sub_inst in inst.sinon:
                    self.executer_instruction(sub_inst)

        elif isinstance(inst, Pour):
            nom_indice = inst.indice.nom
            val_debut = self.evaluer_expression(inst.debut)
            val_fin = self.evaluer_expression(inst.fin)
            val_pas = self.evaluer_expression(inst.pas)

            if val_pas == 0:
                self.gestion_erreur("Le pas d'une boucle 'pour' ne peut pas être nul // The 'pour' loop step cannot be zero", inst.ligne)

            self.env_courant.definir(nom_indice, val_debut)

            while True:
                courant = self.env_courant.obtenir(nom_indice, inst.ligne)
                if (val_pas > 0 and courant > val_fin) or (val_pas < 0 and courant < val_fin):
                    break
                for sub_inst in inst.corps:
                    self.executer_instruction(sub_inst)
                courant = self.env_courant.obtenir(nom_indice, inst.ligne)
                self.env_courant.modifier(nom_indice, courant + val_pas, inst.ligne)

        elif isinstance(inst, TantQue):
            while self.evaluer_expression(inst.condition):
                for sub_inst in inst.corps:
                    self.executer_instruction(sub_inst)

        elif isinstance(inst, Repeter):
            while True:
                for sub_inst in inst.corps:
                    self.executer_instruction(sub_inst)
                if self.evaluer_expression(inst.condition):
                    break

        elif isinstance(inst, Retourne):
            valeur = self.evaluer_expression(inst.valeur)
            raise SignalRetour(valeur)

        elif isinstance(inst, AppelInstruction):
            procedure: Procedure = self.procedures[inst.nom]
            arguments = [self.evaluer_expression(arg) for arg in inst.arguments]

            ancien_env = self.env_courant
            env_proc = Environnement(parent=None)
            self.env_courant = env_proc

            for parametre, arg in zip(procedure.parametres, arguments):
                if parametre.est_tableau and isinstance(arg, list):
                    arg = self.copie_profonde(arg)

                if parametre.type == "reel" and isinstance(arg, int) and not isinstance(arg, bool):
                    arg = float(arg)
                self.env_courant.definir(parametre.nom, arg)

            for decl in procedure.declarations:
                self.executer_instruction(decl)

            for sub_inst in procedure.corps:
                self.executer_instruction(sub_inst)

            self.env_courant = ancien_env
                                

        
    
