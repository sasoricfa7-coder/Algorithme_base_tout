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
from TYPES_CREER.__lexer import Token

#Methodes reliées au parseur
from PARSEUR.methode_base import Methode_Base
#inchangé
from PARSEUR.parse_structure import Parse_Structure
#algorithme, fonction, procedure, parametres
from PARSEUR.parse_declarations import Parse_Declarations
#declaration, constante, variable
from PARSEUR.parse_instructions import Parse_Instructions
#instruction, affectation, ecrire, lire
from PARSEUR.parse_controle import Parse_Controle
#si, cas, pour, tant_que, repeter
from PARSEUR.parse_logique import Parse_Logique
#ou, et, non, comparaison
from PARSEUR.parse_arithmetique import Parse_Arithmetique
#additif, multiplicatif, unaire, puissance, primaire

#------------PARSEUR-------------------------------------------
class Parseur(
    Methode_Base,
    Parse_Structure,
    Parse_Declarations,
    Parse_Instructions,
    Parse_Controle,
    Parse_Logique,
    Parse_Arithmetique,
):

    def __init__(self, tokens: list[Token]) -> None :
        self.tokens: list[Token] = tokens
        self.position: int = 0
        self.fonctions_bases = Fonctions_Bases

        self._dispatch_instruction = {
            "ecrire": self.parse_ecrire,
            "lire": self.parse_lire,
            "si": self.parse_si,
            "cas": self.parse_cas,
            "pour": self.parse_pour,
            "tant que": self.parse_tant_que,
            "repeter": self.parse_repeter,
            "retourne": self.parse_retourne,
        }

        self.ast: Algorithme = self.parse_programme()

    def parse_programme(self) -> Algorithme:
        return self.parse_algorithme()

    def parse_instructions(self) -> list[Instruction]:
        resultats: list[Instruction] = []
        while not self.est_fin_bloc():
            resultats.append(self.parse_instruction())
            self.fin_de_ligne()
        return resultats

    def parse_corps(self) : # Lui ne gère que les cas ou on est entourer debut ... fin
        self.consommer("mots_cles", "debut")
        corps: list[Instruction] = self.parse_instructions()
        self.consommer("mots_cles", "fin")
        return corps

    def parse_expression(self) -> Expression:
        return self.parse_ou_expr()
