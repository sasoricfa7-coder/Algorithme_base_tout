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

from INTERPRETEUR.interpreteur_base import Interpreteur_Base
from INTERPRETEUR.interpreteur_tableaux import Interpreteur_Tableaux
from INTERPRETEUR.interpreteur_expressions import Interpreteur_Expressions
from INTERPRETEUR.interpreteur_declarations import Interpreteur_Declarations
from INTERPRETEUR.interpreteur_affectations import Interpreteur_Affectations
from INTERPRETEUR.interpreteur_controle import Interpreteur_Controle
from INTERPRETEUR.interpreteur_io import Interpreteur_IO
from INTERPRETEUR.interpreteur_appels import Interpreteur_Appels

class Interpreteur(
    Interpreteur_Base,          # 1. __init__, dispatch
    Interpreteur_Tableaux,      # 2. lire_tableau, ecrire_tableau
    Interpreteur_Expressions,   # 3. evaluer_expression
    Interpreteur_Declarations,  # 4. déclarations
    Interpreteur_Affectations,  # 5. affectations
    Interpreteur_Controle,      # 6. structures de contrôle
    Interpreteur_IO,            # 7. ecrire, lire
    Interpreteur_Appels,        # 8. appels de procédures
):
    pass
