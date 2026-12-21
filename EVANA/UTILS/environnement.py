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
from dataclasses import dataclass, field
from UTILS.erreur import erreur
from typing import Any

@dataclass
class Environnement:
    dict_valeur: dict = field(default_factory=dict)
    parent: Environnement | None = None

    def erreur(self, message: str="", ligne: int = -1):
        message = f"Interpréteur → {message}"
        erreur(message, ligne)

    def definir(self, nom: str, valeur, ligne: int = -1) -> None:
        self.dict_valeur[nom] = valeur

    def obtenir(self, nom: str, ligne: int = -1) -> Any:
        if nom in self.dict_valeur:
            return self.dict_valeur[nom]

        if self.parent is not None:
            return self.parent.obtenir(nom, ligne)
        self.erreur(f"{nom} inconnu", ligne)

    def modifier(self, nom: str, valeur, ligne: int = -1) -> None:
        if nom in self.dict_valeur:
            self.dict_valeur[nom] = valeur
            return

        if self.parent is not None:
            self.parent.modifier(nom, valeur, ligne)
            return
        self.erreur(f"{nom} valeur inconnue", ligne)
