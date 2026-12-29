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

from TYPES_CREER.__parseur import *
from TYPES_CREER.__semantique import *
from SEMANTIQUE.tables import TableSymboles
from SEMANTIQUE.symbole import Symbole

class semantique_expressions:

    def verifier_appel_bibliotheque(self, expr) -> str:
        # 1. Calculer d'abord les types des arguments
        types_recus = [self.obtenir_type_expression(arg, est_condition=False) for arg in expr.arguments]

        if expr.nom in BIBLIOTHEQUE_LISTES and types_recus and types_recus[0].startswith("liste "):
            nat = BIBLIOTHEQUE_LISTES[expr.nom]
        elif expr.nom in BIBLIOTHEQUE:
            nat = BIBLIOTHEQUE[expr.nom]
        else:
            self.tables.erreur(
                message=f"{expr.nom} : le premier argument doit être une liste // {expr.nom}: the first argument must be a list 🚫",
                ligne=expr.ligne,
            )

        if len(expr.arguments) != len(nat.arguments):
            self.tables.erreur(
                message=f""" 
La fonction '{expr.nom}' attend {len(nat.arguments)} argument(s), mais en reçoit {len(expr.arguments)} // Function '{expr.nom}' expects {len(nat.arguments)} argument(s), got {len(expr.arguments)} 🚫
                """,
                ligne=expr.ligne,
            )

        if expr.nom == "trier" and types_recus[0] == "liste booleen":
            self.tables.erreur(
                message=f"{expr.nom} : impossible de trier une liste de booléens, ils n'ont pas d'ordre // {expr.nom}: cannot sort a list of booleans, they have no order 🚫",
                ligne=expr.ligne,
            )

        type_element: str = ""
        for position, (recu, attendu) in enumerate(zip(types_recus, nat.arguments), start=1):
            ok: bool = False
            if attendu == "numerique":
                ok = True if recu in ("entier", "reel") else False
            elif attendu == "chaine":
                ok = True if recu in ("chaine", "caractere") else False
            elif attendu == "liste":
                if recu.startswith("liste "):
                    if type_element and recu != "liste " + type_element and nat.arguments.count("liste") > 1:
                        self.tables.erreur(
                            message=f"{expr.nom} : les deux listes doivent avoir le même type ('liste {type_element}' et '{recu}' reçus) // {expr.nom}: both lists must have the same type ('liste {type_element}' and '{recu}' received) 🚫",
                            ligne=expr.ligne,
                        )
                    type_element = recu[len("liste "):]
                    ok = True
            elif attendu == "liste chaine":
                ok = (recu == "liste chaine")
            elif attendu == "liste numerique":
                ok = recu in ("liste entier", "liste reel")
            elif attendu=="element":
                ok = (recu == type_element) or (type_element == "reel" and recu == "entier")
            else:
                ok = True if attendu == recu else False

            if not ok:
                if attendu == "element":
                    self.tables.erreur(
                        message=f"{expr.nom} : la liste est de type '{type_element}', ses éléments doivent être de type '{type_element}', pas '{recu}' // {expr.nom}: the list is of type '{type_element}', its elements must be of type '{type_element}', not '{recu}' 🚫",
                        ligne=expr.ligne,
                    )
                if attendu in ("liste", "element"):
                    attendu_affiche = type_element
                else:
                    attendu_affiche = attendu
                self.tables.erreur(
                    message=f"""
Argument {position} : type '{attendu_affiche}' attendu, {recu} reçu // Argument {position} of '{expr.nom}': expected '{attendu_affiche}', got {recu} 🚫
                    """,
                    ligne=expr.ligne,
                )
        if nat.retour == "numerique":
            retour: str = "reel" if any("reel" in t for t in types_recus) else "entier"
        elif nat.retour == "liste":
            retour = types_recus[0] if types_recus[0].startswith("liste ") else "liste chaine"
        else:
            retour: str = nat.retour
        return retour

    def obtenir_type_expression(self, expr: Expression, est_condition: bool = False) -> str:
        if isinstance(expr, Nombre):
            return "entier" if isinstance(expr.valeur, int) else "reel"
        elif isinstance(expr, Caractere):
            return "caractere"
        elif isinstance(expr, ChaineCaractere):
            return "chaine"
        elif isinstance(expr, Booleen):
            return "booleen"
        elif isinstance(expr, Identifiant):

            # V2 : identifiant d'un moteur (constante)
            if expr.nom in self.moteurs_noms and not self.tables.est_declare(expr.nom):
                self.moteurs_utilises.add(expr.nom)
                return "inconnu"

            symbole = self.tables.rechercher(expr.nom, expr.ligne)

            if not symbole.est_initialise:
                self.tables.erreur(f"La variable '{expr.nom}' est utilisée avant d'être initialisée 🚫", expr.ligne)
            symbole.est_utilise = True
            if not est_condition:
                symbole.est_consomme = True
            if symbole.nature == "tableau":
                return f"tableau {symbole.type}"
            if symbole.nature == "liste":
                return f"liste {symbole.type}"
            return symbole.type

        elif isinstance(expr, Indexation):
            symbole = self.tables.rechercher(expr.nom, expr.ligne)

            if symbole.nature not in ("tableau", "liste"):
                self.tables.erreur(f"La variable '{expr.nom}' est de type '{symbole.type}', ce n'est pas un tableau/liste. Impossible d'utiliser des parenthèses. 🚫", expr.ligne)

            if symbole.nature == "liste" and not expr.crochets:
                self.tables.erreur(
                    f"'{expr.nom}' est une liste : utilisez des crochets, par exemple {expr.nom}[0] // '{expr.nom}' is a list: use square brackets, for example {expr.nom}[0] 🚫",
                    expr.ligne,
                )

            if symbole.nature == "tableau" and expr.crochets:
                self.tables.erreur(
                    f"'{expr.nom}' est un tableau : utilisez des parenthèses, par exemple {expr.nom}(0) // '{expr.nom}' is an array: use parentheses, for example {expr.nom}(0) 🚫",
                    expr.ligne,
                )

            if symbole.nature == "liste" and len(expr.indices) != 1:
                self.tables.erreur(
                    f"Une liste n'a qu'un seul indice : {expr.nom}[i] // A list has only one index: {expr.nom}[i] 🚫",
                    expr.ligne,
                )
            if not symbole.est_initialise:
                self.tables.erreur(f"Le tableau '{expr.nom}' est utilisé avant d'être initialisé 🚫", expr.ligne)

            symbole.est_utilise = True

            if not est_condition:
                symbole.est_consomme = True

            for indice in expr.indices:
                type_indice = self.obtenir_type_expression(indice, est_condition)
                if type_indice != "entier":
                    self.tables.erreur(f"L'indice de '{expr.nom}' doit être un entier, pas '{type_indice}' // The index of '{expr.nom}' must be an integer, not '{type_indice}' 🚫", expr.ligne)
            return symbole.type
        elif isinstance(expr, AppelFonction):

            # V1 : appel de moteur externe → type inconnu
            if expr.nom in self.moteurs_noms:
                self.moteurs_utilises.add(expr.nom)
                for arg in expr.arguments:
                    self.obtenir_type_expression(arg, est_condition=False)
                return "inconnu"

            if expr.nom in BIBLIOTHEQUE_LISTES and expr.nom not in BIBLIOTHEQUE and not self.tables.est_declare(expr.nom):
                nat = BIBLIOTHEQUE_LISTES[expr.nom]
                if nat.retour == "rien":
                    self.tables.erreur(f"{expr.nom} est une instruction, elle ne renvoie pas de valeur // {expr.nom} is a statement, it returns no value 🚫", expr.ligne)
                else:
                    expr.natif = True
                    return self.verifier_appel_bibliotheque(expr)

            if expr.nom in BIBLIOTHEQUE:    
                if not self.tables.est_declare(expr.nom):
                    expr.natif = True
                    return self.verifier_appel_bibliotheque(expr)
                

            if expr.nom in Fonctions_Bases:
                if len(expr.arguments) != 1:
                    self.tables.erreur(f"La fonction '{expr.nom}' prend exactement un argument.", expr.ligne)
                type_arg = self.obtenir_type_expression(expr.arguments[0])

                # ✅ V4.1 : validation des conversions
                match expr.nom:
                    case "chaine":
                        if type_arg == "chaine":
                            self.tables.erreur(
                                "chaine() : conversion inutile, l'argument est déjà une chaîne",
                                expr.ligne,
                            )
                        if type_arg.startswith("tableau"):
                            self.tables.erreur(
                                "chaine() : impossible de convertir un tableau en chaîne",
                                expr.ligne,
                            )
                    case "entier":
                        if type_arg == "entier":
                            self.tables.erreur(
                                "entier() : conversion inutile, l'argument est déjà un entier",
                                expr.ligne,
                            )
                        if type_arg not in ("reel", "chaine", "inconnu"):
                            self.tables.erreur(
                                f"entier() : impossible de convertir '{type_arg}' en entier",
                                expr.ligne,
                            )
                    case "reel":
                        if type_arg == "reel":
                            self.tables.erreur(
                                "reel() : conversion inutile, l'argument est déjà un réel",
                                expr.ligne,
                            )
                        if type_arg not in ("entier", "chaine", "inconnu"):
                            self.tables.erreur(
                                f"reel() : impossible de convertir '{type_arg}' en réel",
                                expr.ligne,
                            )

                return expr.nom

            symbole = self.tables.rechercher(expr.nom, expr.ligne)
            symbole.est_utilise = True

            # ✅ CAS 1 : C'est un tableau → c'est une indexation
            if symbole.nature == "tableau":
                for arg in expr.arguments:
                    if self.obtenir_type_expression(arg, est_condition=False) != "entier":
                        self.tables.erreur(f"L'indice du tableau '{expr.nom}' doit être un entier.", expr.ligne)
                return symbole.type

            if symbole.nature == "liste":
                self.tables.erreur(
                    f"'{expr.nom}' est une liste : utilisez des crochets, par exemple {expr.nom}[0] // '{expr.nom}' is a list: use square brackets, for example {expr.nom}[0] 🚫",
                    expr.ligne,
                )

            # ✅ CAS 2 : C'est une fonction → c'est un appel
            if symbole.nature == "fonction":
                types_args = [self.obtenir_type_expression(arg, est_condition=False) for arg in expr.arguments]
                if len(types_args) != len(symbole.parametres):
                    self.tables.erreur(f"La fonction '{expr.nom}' attend {len(symbole.parametres)} argument(s), mais en reçoit {len(types_args)} // Function '{expr.nom}' expects {len(symbole.parametres)} argument(s), got {len(types_args)} 🚫", expr.ligne)
                for position, (recu, attendu) in enumerate(zip(types_args, symbole.parametres), start=1):
                    if recu != attendu and not (recu == "entier" and attendu == "reel") and not (recu == "liste vide" and attendu.startswith("liste ")):
                        self.tables.erreur(f"Argument {position} de '{expr.nom}' : type '{attendu}' attendu, '{recu}' reçu // Argument {position} of '{expr.nom}': expected '{attendu}', got '{recu}' 🚫", expr.ligne)
                return symbole.type

            if symbole.nature == "liste":
                if len(expr.arguments) != 1:
                    self.tables.erreur(
                        "Une liste ne supporte qu'un seul indice // A list only supports a single index 🚫",
                        expr.ligne,
                    )

                for arg in expr.arguments:
                    if self.obtenir_type_expression(arg, est_condition=False) != "entier":
                        self.tables.erreur(f"L'indice d'une liste '{expr.nom}' doit être un entier.", expr.ligne)
                return symbole.type

            self.tables.erreur(f"'{expr.nom}' n'est ni une fonction ni un tableau. Impossible d'utiliser des parenthèses. 🚫", expr.ligne)

        elif isinstance(expr, OperationBinaire):
            type_g = self.obtenir_type_expression(expr.gauche, est_condition)
            if expr.operateur in ("/", "div", "mod"):
                if isinstance(expr.droite, Nombre) and expr.droite.valeur == 0:
                    self.tables.erreur("Division par zéro détectée à la compilation // Division by zero at compile time 🚫", expr.ligne)
            type_d = self.obtenir_type_expression(expr.droite, est_condition)

            if expr.operateur in ("=", "<>", "<", ">", "<=", ">="):
                if type_g.startswith("tableau") or type_d.startswith("tableau"):
                    self.tables.erreur("Un tableau ne peut pas être comparé directement : comparez ses éléments // An array cannot be compared directly 🚫", expr.ligne)
                if type_g.startswith("liste") or type_d.startswith("liste"):
                    self.tables.erreur(
                        "Une liste ne peut pas être comparée directement : comparez ses éléments // A list cannot be compared directly 🚫",
                        expr.ligne,
                    )
                memes_familles = (type_g in numeriques and type_d in numeriques) or (type_g in textes and type_d in textes) or type_g == type_d
                if not memes_familles:
                    self.tables.erreur(f"Comparaison impossible entre '{type_g}' et '{type_d}' // Cannot compare '{type_g}' with '{type_d}' 🚫", expr.ligne)
                if expr.operateur in ("<", ">", "<=", ">=") and type_g == "booleen":
                    self.tables.erreur("Les opérateurs <, >, <= et >= ne s'appliquent pas aux booléens // Ordering operators do not apply to booleans 🚫", expr.ligne)
                return "booleen"

            elif expr.operateur in ("et", "ou"):
                if type_g != "booleen" or type_d != "booleen":
                    self.tables.erreur(f"Les opérateurs 'et'/'ou' exigent des booléens, pas '{type_g}' et '{type_d}'.", expr.ligne)
                return "booleen"

            elif expr.operateur in ("+", "-", "*", "/", "div", "mod", "^"):
                if type_g not in types_supporter or type_d not in types_supporter:
                    self.tables.erreur(f"L'opérateur '{expr.operateur}' exige deux nombres, pas '{type_g}' et '{type_d}' // Operator '{expr.operateur}' requires two numbers 🚫", expr.ligne)
                if expr.operateur == "/":
                    return "reel"
                if expr.operateur in ("div", "mod"):
                    return "entier"
                return "entier" if type_g != "reel" and type_d != "reel" else "reel"

        elif isinstance(expr, OperationUnaire):
            type_op = self.obtenir_type_expression(expr.operande, est_condition)
            if expr.operateur == "non":
                if type_op != "booleen":
                    self.tables.erreur("L'opérateur 'non' s'applique uniquement à un booléen.", expr.ligne)
                return "booleen"
            if type_op not in ("entier", "reel"):
                self.tables.erreur(f"L'opérateur unaire '{expr.operateur}' exige un nombre, pas '{type_op}' // Unary '{expr.operateur}' requires a number 🚫", expr.ligne)
            return type_op

        elif isinstance(expr, ListeLitterale):
            if not expr.elements:
                return "liste vide"
            type_elem = self.obtenir_type_expression(expr.elements[0])
            for elem in expr.elements[1:]:
                if self.obtenir_type_expression(elem) != type_elem:
                    self.tables.erreur(
                        f"Tous les éléments d'une liste doivent être du même type : '{type_elem}' attendu, '{type_autre}' reçu // All elements of a list must have the same type: '{type_elem}' expected, '{type_autre}' received 🚫",
                        expr.ligne,
                    )
            return f"liste {type_elem}"

        elif isinstance(expr, Interpolation):
            for partie in expr.parties:
                type_partie = self.obtenir_type_expression(partie, est_condition)
                if type_partie.startswith("tableau"):
                    self.tables.erreur(
                        f"Un tableau ne peut pas être interpolé dans une chaîne : "
                        f"interpolé ses éléments un par un 🚫",
                        expr.ligne,
                    )
            return "chaine"

        else:
            self.tables.erreur("Inconnu", expr.ligne)

    def simplifier(self, expr: Expression) -> Expression:
        if isinstance(expr, OperationUnaire):
            if expr.operateur == "+":
                return self.simplifier(expr.operande)

            if expr.operateur == "-" and isinstance(expr.operande, OperationUnaire) and expr.operande.operateur == "-":
                return self.simplifier(expr.operande.operande)

            if expr.operateur == "-" and isinstance(expr.operande, OperationUnaire):
                return self.simplifier(expr.operande)

            return OperationUnaire(expr.operateur, self.simplifier(expr.operande))

        if isinstance(expr, OperationBinaire):
            return OperationBinaire(expr.operateur, self.simplifier(expr.gauche), self.simplifier(expr.droite))

        return expr

    def est_tautologie(self, condition) -> bool:
        if not isinstance(condition, OperationBinaire):
            return False
        if condition.operateur not in ("=", "<=", ">=", "<", ">", "<>"):
            return False

        if condition.operateur in ("=", "<=", ">=", "<", ">", "<>"):
            gauche_simplifier = self.simplifier(condition.gauche)
            droite_simplifier = self.simplifier(condition.droite)

            if droite_simplifier == gauche_simplifier:
                return True

        return False

    def verifier_pas_tautologie(self, condition):
        if self.est_tautologie(condition) :
            self.tables.erreur("Comparaison tautologique détectée : les deux côtés sont identiques 🚫", condition.ligne)

    def valeur_constante(self, expr):
        """Valeur d'un nombre littéral (éventuellement signé : -1), sinon None."""
        if isinstance(expr, Nombre):
            return expr.valeur
        if isinstance(expr, OperationUnaire) and expr.operateur in ("+", "-") and isinstance(expr.operande, Nombre):
            return -expr.operande.valeur if expr.operateur == "-" else expr.operande.valeur
        return None

