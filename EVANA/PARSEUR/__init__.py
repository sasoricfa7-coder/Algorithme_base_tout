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

from .parseur import Parseur

#Methodes reliées au parseur
from .methode_base import Methode_Base
#inchangé
from .parse_structure import Parse_Structure
#algorithme, fonction, procedure, parametres
from .parse_declarations import Parse_Declarations
#declaration, constante, variable
from .parse_instructions import Parse_Instructions
#instruction, affectation, ecrire, lire
from .parse_controle import Parse_Controle
#si, cas, pour, tant_que, repeter
from .parse_logique import Parse_Logique
#ou, et, non, comparaison
from .parse_arithmetique import Parse_Arithmetique
#additif, multiplicatif, unaire, puissance, primaire
