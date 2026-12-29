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

from INTERPRETEUR.interpreteur_base import SignalRetour
from UTILS.environnement import Environnement
from TYPES_CREER.__parseur import *
from MOTEURS import MOTEURS

class Interpreteur_Expressions:

    def evaluer_expression(self, un_cas):
        if isinstance(un_cas, (Nombre, ChaineCaractere, Caractere, Booleen)):
            if isinstance(un_cas, Booleen):
                return False if un_cas.valeur == "faux" or un_cas.valeur is False else True
            return un_cas.valeur

        if isinstance(un_cas, Identifiant):
            if un_cas.nom in self.moteurs_noms and un_cas.nom not in self.env_courant.dict_valeur:
                m = self.moteurs_noms[un_cas.nom]
                moteur = MOTEURS[m.moteur]
                try:
                    valeur = moteur.charger(m.module_original, m.nom_externe)
                except (Exception, SystemExit) as e:
                    moteur.erreur(e, un_cas.ligne)
                return moteur.depuis_moteur(valeur, un_cas.ligne)
            return self.env_courant.obtenir(un_cas.nom, un_cas.ligne)

        if isinstance(un_cas, OperationBinaire):
            gauche = self.evaluer_expression(un_cas.gauche)
            if un_cas.operateur == "et" and gauche is False:
                return False
            if un_cas.operateur == "ou" and gauche is True:
                return True
            droite = self.evaluer_expression(un_cas.droite)
            self.verifier_operandes(gauche, droite, un_cas.operateur, un_cas.ligne)
            return self.operation_binaire(gauche, droite, un_cas.operateur, un_cas.ligne)

        if isinstance(un_cas, OperationUnaire):
            operande = self.evaluer_expression(un_cas.operande)
            self.verifier_unaire(operande, un_cas.operateur, un_cas.ligne)
            if un_cas.operateur == "-":
                return -operande
            elif un_cas.operateur == "+":
                return operande
            elif un_cas.operateur == "non":
                return not operande
            return not operande

        if isinstance(un_cas, AppelFonction):
            # V1 : appel de moteur externe
            if un_cas.nom in self.moteurs_noms:
                m = self.moteurs_noms[un_cas.nom]
                moteur = MOTEURS[m.moteur]
                args_eval = [self.evaluer_expression(arg) for arg in un_cas.arguments]
                args_moteur = [moteur.vers_moteur(a) for a in args_eval]
                try:
                    fonction = moteur.charger(m.module_original, m.nom_externe)
                    resultat = fonction(*args_moteur)
                except (Exception, SystemExit) as e:
                    moteur.erreur(e, un_cas.ligne)
                return moteur.depuis_moteur(resultat, un_cas.ligne)

            if un_cas.natif:
                arguments = [
                    self.evaluer_expression(arg)
                    for arg in un_cas.arguments
                ]
                try:
                    if arguments and isinstance(arguments[0], list) and un_cas.nom in BIBLIOTHEQUE_LISTES:
                        return BIBLIOTHEQUE_LISTES[un_cas.nom].fonction(*arguments)
                    return BIBLIOTHEQUE[un_cas.nom].fonction(*arguments)
                except ErreurNative as e:
                    self.gestion_erreur(
                        str(e),
                        un_cas.ligne,
                    )

            if un_cas.nom in Fonctions_Bases:
                valeur = self.evaluer_expression(un_cas.arguments[0])
                try:
                    match (un_cas.nom):
                        case "entier":
                            if isinstance(valeur, bool):
                                self.gestion_erreur(
                                    "Convertion d'un booléen en entier est interdite.",
                                    un_cas.ligne,
                                )
                            valeur_retour = int(valeur)
                        case "reel":
                            if isinstance(valeur, bool):
                                self.gestion_erreur(
                                    "Convertion d'un booléen en réel est interdite.",
                                    un_cas.ligne,
                                )
                            valeur_retour = float(valeur)
                        case "chaine":
                            if isinstance(valeur, bool):
                                valeur_retour = "VRAI" if valeur else "FAUX"
                            else:
                                valeur_retour = str(valeur)
                        
                        case _: self.gestion_erreur(
                            f"{un_cas.nom} : convertion non pris en charge",
                            un_cas.ligne,
                        )

                    return valeur_retour
                except(ValueError, TypeError):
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
            anciens_types = dict(self.tout_type)
            env_fonction = Environnement(parent=None)
            self.env_courant = env_fonction

            for parametre, arg in zip(noeud.parametres, arguments):
                if (
                    (parametre.est_tableau or parametre.est_liste) and isinstance(arg, list)
                ):
                    arg = self.copie_profonde(arg)
                    self.tout_type[parametre.nom] = ("tableau " if parametre.est_tableau else "liste " if parametre.est_liste else "") + parametre.type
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

            self.tout_type = anciens_types
            self.env_courant = ancien_env
            return valeur_retour

        if isinstance(un_cas, Interpolation):
            morceaux = []
            for partie in un_cas.parties:
                val = self.evaluer_expression(partie)
                if isinstance(val, bool):
                    morceaux.append("VRAI" if val else "FAUX")
                elif isinstance(val, (int, float)):
                    morceaux.append(self.formater(val))
                elif isinstance(val, list):
                    morceaux.append(self.texte_valeur(val))
                else:
                    morceaux.append(str(val))
            return "".join(morceaux)

        if isinstance(un_cas, ListeLitterale):
            return [self.evaluer_expression(el) for el in un_cas.elements]

        if isinstance(un_cas, Indexation):
            tableau = self.env_courant.obtenir(un_cas.nom, un_cas.ligne)

            if not isinstance(tableau, list):
                self.gestion_erreur(f"La variable '{un_cas.nom}' n'est pas un tableau, impossible d'utiliser des paranthèses.", un_cas.ligne)
            indices = [self.evaluer_expression(idx) for idx in un_cas.indices]
            for idx in indices:
                if not isinstance(idx, int):
                    self.gestion_erreur(f"{un_cas.nom} : les indices d'un tableau doivent toujours être des entiers.", un_cas.ligne)
            return self.lire_tableau(tableau, indices, un_cas.ligne, negatifs=un_cas.crochets)

        else:
            self.gestion_erreur("Cas inconnu", un_cas.ligne)

    # --- Contrôle à l'exécution : une valeur venue d'un moteur n'a pas de type connu avant ---
    def nature(self, valeur) -> str:
        if isinstance(valeur, bool): return "booleen"
        if isinstance(valeur, int): return "entier"
        if isinstance(valeur, float): return "reel"
        if isinstance(valeur, str): return "chaine"
        if isinstance(valeur, list): return "tableau"
        return type(valeur).__name__

    def est_nombre(self, valeur) -> bool:
        return isinstance(valeur, (int, float)) and not isinstance(valeur, bool)

    def verifier_operandes(self, gauche, droite, operateur, ligne: int = -1) -> None:
        deux_nombres = self.est_nombre(gauche) and self.est_nombre(droite)
        deux_textes = isinstance(gauche, str) and isinstance(droite, str)
        deux_booleens = isinstance(gauche, bool) and isinstance(droite, bool)
        if operateur in ("+", "-", "*", "/", "^", "div", "mod"):
            ok, fr, en = deux_nombres, "deux nombres", "two numbers"
        elif operateur in ("<", "<=", ">", ">="):
            ok, fr, en = deux_nombres or deux_textes, "deux nombres ou deux textes", "two numbers or two texts"
        elif operateur in ("=", "<>"):
            ok, fr, en = deux_nombres or deux_textes or deux_booleens, "deux valeurs de même nature", "two values of the same kind"
        elif operateur in ("et", "ou"):
            ok, fr, en = deux_booleens, "deux booléens", "two booleans"
        else:
            return
        if not ok:
            g, d = self.nature(gauche), self.nature(droite)
            self.gestion_erreur(
                f"L'opérateur '{operateur}' exige {fr} : reçu '{g}' et '{d}' // "
                f"Operator '{operateur}' requires {en}: got '{g}' and '{d}' 🚫",
                ligne,
            )

    def verifier_unaire(self, operande, operateur, ligne: int = -1) -> None:
        if operateur in ("-", "+") and not self.est_nombre(operande):
            self.gestion_erreur(
                f"L'opérateur unaire '{operateur}' exige un nombre : reçu '{self.nature(operande)}' // Unary '{operateur}' requires a number 🚫",
                ligne,
            )
        elif operateur == "non" and not isinstance(operande, bool):
            self.gestion_erreur(
                f"L'opérateur 'non' exige un booléen : reçu '{self.nature(operande)}' // 'non' requires a boolean 🚫",
                ligne,
            )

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

