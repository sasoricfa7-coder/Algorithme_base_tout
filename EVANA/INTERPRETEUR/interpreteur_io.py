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

    def executer_lire(self, inst):
        for cible in inst.cibles:
            nom = cible.nom
            match self.tout_type[nom]:
                case "entier":
                    valide: bool = True
                    while(valide):
                        saisie: int = 0
                        try:
                            saisie = int(input())
                            if not str(saisie).isascii():
                                self.gestion_erreur(
                                    f"{nom} : un nombre ne doit contenir que des chiffres ASCII (reçu : '{saisie}')",
                                    inst.ligne,
                                    warning=True
                                )
                            else:
                                valide = False
                        except ValueError:
                            self.gestion_erreur(
                                f"{nom} est un entier et ne peut pas recevoir '{saisie}'",
                                inst.ligne,
                                warning=True,
                            )
                            print("Essayer a nouveau : ")

                case "reel":
                    valide: bool = True
                    while(valide):
                        saisie: float = 0.0
                        try:
                            saisie = float(input())
                            if not str(saisie).isascii():
                                self.gestion_erreur(
                                    f"{nom} : un réel ne doit contenir que des chiffres ASCII (reçu : '{saisie}')",
                                    inst.ligne,
                                    warning=True
                                )
                                continue
                            if not math.isfinite(saisie):
                                self.gestion_erreur(
                                    f"{nom} est un réel et ne peut pas recevoir 'nan' ou 'inf'",
                                    inst.ligne,
                                    warning=True,
                                )
                                print("Essayer a nouveau : ")
                                continue
                            valide = False
                        except ValueError:
                            self.gestion_erreur(
                                f"{nom} est un réel et ne peut pas recevoir '{saisie}'",
                                inst.ligne,
                                warning=True,
                            )
                            print("Essayer a nouveau : ")
  
                case "booleen":
                    self.gestion_erreur("On ne peut pas affecter un contenu à un booléen", inst.ligne)
                case "caractere":
                    saisie: str = input()
                    while(len(saisie) != 1):
                        self.gestion_erreur(
                            f"{nom} est un caractère et doit recevoir qu'un seul élément",
                            inst.ligne,
                            warning=True,
                        )
                        print("Essayer a nouveau : ")
                        saisie = input()

                case _:
                    saisie: str = input()
                        
            if isinstance(cible, Identifiant):
                self.env_courant.modifier(nom, saisie, inst.ligne)
            else:
                tableau = self.env_courant.obtenir(nom, inst.ligne)
                indices = [self.evaluer_expression(idx) for idx in cible.indices]
                self.ecrire_tableau(tableau, indices, saisie, inst.ligne)
