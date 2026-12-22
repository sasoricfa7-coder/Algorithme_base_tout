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

class Interpreteur_Affectations:
    def executer_affectation(self, inst):
        valeur = self.evaluer_expression(inst.valeur)
        nom = inst.cible.nom
        if self.tout_type.get(nom) == "reel" and isinstance(valeur, int):
            valeur = float(valeur)
        if isinstance(inst.cible, Identifiant):
            type_cible = self.tout_type.get(nom)
            if type_cible is not None:
                self.exiger_type(valeur, type_cible, inst.ligne)
            if isinstance(valeur, list):
                self.env_courant.modifier(nom, self.copie_profonde(self.env_courant.obtenir(nom, inst.ligne)), inst.ligne)
            else:
                self.env_courant.modifier(nom, valeur, inst.ligne)

        else:
            tableau = self.env_courant.obtenir(nom, inst.ligne)
            indices = [self.evaluer_expression(idx) for idx in inst.cible.indices]
            self.ecrire_tableau(tableau, indices, valeur, inst.ligne, negatifs=inst.cible.crochets)
