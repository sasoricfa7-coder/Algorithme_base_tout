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

from dataclasses import dataclass, field

#Fichiers externes
from TYPES_CREER.__parseur import *
from SEMANTIQUE.tables import TableSymboles
from SEMANTIQUE.symbole import Symbole
#Methodes
from SEMANTIQUE.semantique_base import semantique_base
from SEMANTIQUE.semantique_expressions import semantique_expressions
from SEMANTIQUE.semantique_structure import semantique_structure
from SEMANTIQUE.semantique_controle import semantique_controle
from SEMANTIQUE.semantique_instructions import semantique_instructions
from SEMANTIQUE.semantique_inutile import semantique_inutile

@dataclass
class AnalyseurSemantique(
    semantique_base,          # primitives (erreur, dispatch)
    semantique_expressions,   # obtenir_type_expression (utilisé partout)
    semantique_structure,     # fonctions/procédures
    semantique_controle,      # si, cas, pour, etc.
    semantique_instructions,  # affectation, ecrire, lire, appel
    semantique_inutile,       # tout ce qui est inutile
):
    ast: Algorithme
    tables: TableSymboles = field(default_factory=TableSymboles)
    fonction_courante: Fonction | None = None
