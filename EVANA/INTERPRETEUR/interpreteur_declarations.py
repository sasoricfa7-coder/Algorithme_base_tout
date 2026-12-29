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

class Interpreteur_Declarations:

    def executer_declaration_constante(self, inst)->None:
        self.tout_type[inst.nom] = inst.type
        self.env_courant.definir(inst.nom, self.evaluer_expression(inst.valeur))

    def executer_declaration_variable(self, inst)->None:
        self.tout_type[inst.nom] = inst.type
        self.env_courant.definir(inst.nom, self.aide_moi(inst.type))

    def executer_declaration_tableau(self, inst)->None:
        self.tout_type[inst.nom] = f"tableau {inst.type}" if inst.type else "tableau"
        if inst.type is None:
            tableau = [self.evaluer_expression(el) for el in inst.valeurs_initiales]
        else:
            valeur = self.aide_moi(inst.type)
            if len(inst.dimensions) == 1:
                dim1 = self.evaluer_expression(inst.dimensions[0])
                self.tableau_trop_grand(inst.nom, dim1, inst.ligne)
                tableau = [valeur for _ in range(dim1)]
            elif len(inst.dimensions) == 2:
                dim1 = self.evaluer_expression(inst.dimensions[0])
                dim2 = self.evaluer_expression(inst.dimensions[1])
                self.tableau_trop_grand(inst.nom, dim1, inst.ligne)
                self.tableau_trop_grand(inst.nom, dim2, inst.ligne)
                self.tableau_trop_grand(inst.nom, dim1 * dim2, inst.ligne)
                tableau = [[valeur for _ in range(dim2)] for _ in range(dim1)]
            else:
                self.gestion_erreur("Tableaux de plus de 2 dimensions non supportés", inst.ligne)
        self.env_courant.definir(inst.nom, tableau)

    def executer_declaration_liste(self, inst)->None:
        if inst.valeurs_initiales is not None:
            # Liste constante : évaluer les valeurs initiales et les stocker
            valeurs = [self.evaluer_expression(el) for el in inst.valeurs_initiales]
            if valeurs:
                premier = valeurs[0]
                if isinstance(premier, bool):   type_elem = "booleen"
                elif isinstance(premier, int):  type_elem = "entier"
                elif isinstance(premier, float): type_elem = "reel"
                elif isinstance(premier, str):  type_elem = "chaine"
                else:                           type_elem = "element"
            else:
                type_elem = inst.type or "element"
            self.tout_type[inst.nom] = f"liste {type_elem}"
            self.env_courant.definir(inst.nom, valeurs)
        else:
            # Liste variable avec type explicite : initialisée vide
            self.tout_type[inst.nom] = f"liste {inst.type}"
            self.env_courant.definir(inst.nom, [])
