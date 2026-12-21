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

class Parse_Logique:

    def parse_ou_expr(self) :
        token_debut = self.token_courant()
        gauche: Expression = self.parse_et_expr()
        
        while self.token_courant()["type"] == "operateurs_logiques" and self.token_courant()["valeur"] == "ou" :
            operateur: str = self.token_courant()["valeur"]
            self.consommer("operateurs_logiques", "ou") # je veux rester coherent
            droite: Expression = self.parse_et_expr()
            gauche = OperationBinaire(operateur, gauche, droite, token_debut["ligne"])

        return gauche

    def parse_et_expr(self) -> Expression:
        token_debut = self.token_courant()
        gauche: Expression = self.parse_non_expr()
        
        while  self.token_courant()["type"] == "operateurs_logiques" and self.token_courant()["valeur"] == "et" :
            operateur: str = self.token_courant()["valeur"]
            self.consommer("operateurs_logiques", "et") # je veux rester coherent
            droite: Expression = self.parse_non_expr()
            gauche = OperationBinaire(operateur, gauche, droite, token_debut["ligne"])

        return gauche

    def parse_non_expr(self) -> Expression:
        token_debut = self.token_courant()
        if  self.token_courant()["type"] == "operateurs_logiques" and self.token_courant()["valeur"] == "non" :
            self.consommer("operateurs_logiques", "non")
            operande: Expression = self.parse_non_expr()
            return OperationUnaire("non", operande, token_debut["ligne"])
        return self.parse_comparaison()

    def parse_comparaison(self) -> Expression:
        token_debut = self.token_courant()
        gauche: Expression = self.parse_additif()
        if self.token_courant()["type"] == "operateurs_comparaison" :
            operateur: str = self.token_courant()["valeur"]
            self.consommer("operateurs_comparaison")
            droite: Expression = self.parse_additif()
            gauche = OperationBinaire(operateur, gauche, droite, token_debut["ligne"])
        return gauche
