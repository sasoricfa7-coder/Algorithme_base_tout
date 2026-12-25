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

import math
from TYPES_CREER.__parseur import *

class Interpreteur_IO:
    def executer_ecrire(self, inst):
        morceaux = []
        for arg in inst.arguments:
            valeur = self.evaluer_expression(arg)
            if isinstance(valeur, bool):
                morceaux.append("VRAI" if valeur else "FAUX")
            elif isinstance(valeur, (int, float)):
                morceaux.append(self.formater(valeur))
            elif isinstance(valeur, list):
                morceaux.append(self.texte_valeur(valeur))
            else:
                morceaux.append(str(valeur))

        sortie = " ".join(morceaux)

        if inst.fin is not None:
            fin_valeur = self.evaluer_expression(inst.fin)
            if isinstance(fin_valeur, bool):
                fin = "VRAI" if fin_valeur else "FAUX"
            elif isinstance(fin_valeur, (int, float)):
                fin = self.formater(fin_valeur)
            else:
                fin = str(fin_valeur)
        else:
            fin = "\n"

        print(sortie, end=fin)

    def convertir_saisie(self, nom: str, type_base: str, saisie: str):
        """Convertit une saisie dans le type attendu. Lève ValueError(message) si elle est invalide."""
        # Saisie à afficher dans un message : tronquée et échappée (une saisie de 100 000 caractères
        # ou contenant un retour à la ligne ne doit ni inonder ni casser l'affichage)
        vue = repr(saisie if len(saisie) <= 40 else saisie[:40] + "…")
        match type_base:
            case "entier":
                if not saisie.isascii():
                    raise ValueError(f"{nom} : un nombre ne doit contenir que des chiffres ASCII (reçu : {vue}) // {nom}: a number must only contain ASCII digits (got: {vue})")
                try:
                    return int(saisie)
                except ValueError:
                    raise ValueError(f"{nom} est un entier et ne peut pas recevoir {vue} // {nom} is an integer and cannot receive {vue}")
            case "reel":
                if not saisie.isascii():
                    raise ValueError(f"{nom} : un nombre ne doit contenir que des chiffres ASCII (reçu : {vue}) // {nom}: a number must only contain ASCII digits (got: {vue})")
                try:
                    valeur = float(saisie)
                except ValueError:
                    raise ValueError(f"{nom} est un réel et ne peut pas recevoir {vue} // {nom} is a real number and cannot receive {vue}")
                if not math.isfinite(valeur):
                    raise ValueError(f"{nom} est un réel et ne peut pas recevoir 'nan' ou 'inf' // {nom} is a real number and cannot receive 'nan' or 'inf'")
                return valeur
            case "caractere":
                if len(saisie) != 1:
                    raise ValueError(f"{nom} est un caractère et doit recevoir un seul élément // {nom} is a character and must receive exactly one element")
                return saisie
            case _:
                return saisie

    def executer_lire(self, inst):
        for cible in inst.cibles:
            nom = cible.nom

            # Type de base (pour les tableaux et les listes : le type des éléments)
            type_cible = self.tout_type[nom]
            if type_cible.startswith("tableau "):
                type_base = type_cible[len("tableau "):]
            elif type_cible.startswith("liste "):
                type_base = type_cible[len("liste "):]
            else:
                type_base = type_cible

            if type_base == "booleen":
                self.gestion_erreur("On ne peut pas affecter un contenu à un booléen", inst.ligne)

            # L'interpréteur redemande tant que la saisie n'est pas valide
            while True:
                saisie = input()
                try:
                    saisie = self.convertir_saisie(nom, type_base, saisie)
                    break
                except ValueError as e:
                    message = str(e)
                    if not isinstance(cible, Identifiant) and type_base in ("entier", "reel", "caractere"):
                        genre_fr, genre_en = ("Le tableau", "The array") if type_cible.startswith("tableau ") else ("La liste", "The list")
                        attendu_fr, attendu_en = {"entier": ("des entiers", "integers"), "reel": ("des réels", "real numbers"), "caractere": ("des caractères (un seul signe)", "characters (a single sign)")}[type_base]
                        vue = repr(saisie if len(saisie) <= 40 else saisie[:40] + "…")
                        message = (f"{genre_fr} '{nom}' est de type '{type_base}' : ses éléments doivent être {attendu_fr}, {vue} est refusé // "
                                   f"{genre_en} '{nom}' is of type '{type_base}': its elements must be {attendu_en}, {vue} is rejected")
                    self.gestion_erreur(message, inst.ligne, warning=True)
                    print("Essayez à nouveau : ")

            if isinstance(cible, Identifiant):
                self.env_courant.modifier(nom, saisie, inst.ligne)
            else:
                tableau = self.env_courant.obtenir(nom, inst.ligne)
                indices = [self.evaluer_expression(idx) for idx in cible.indices]
                self.ecrire_tableau(tableau, indices, saisie, inst.ligne, negatifs=cible.crochets)
