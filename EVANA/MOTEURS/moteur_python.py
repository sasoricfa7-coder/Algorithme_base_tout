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

import importlib
from MOTEURS.moteur_base import MoteurBase


class MoteurPython(MoteurBase):
    nom = "python"

    def __init__(self):
        self._modules: dict = {}

    def noms_publics(self, module: str) -> list[str]:
        mod = self._importer(module)
        if mod is None:
            return []
        noms = getattr(mod, "__all__", None)
        if noms is None:
            noms = [n for n in dir(mod) if not n.startswith("_")]

        resultat = []
        for nom in noms:
            try:
                obj = getattr(mod, nom)
            except AttributeError:
                continue
            if callable(obj):
                resultat.append(nom)
            elif isinstance(obj, (int, float, bool, str)):
                resultat.append(nom)
        return resultat

    def _importer(self, module: str):
        if module not in self._modules:
            try:
                self._modules[module] = importlib.import_module(module)
            except ImportError:
                self._modules[module] = None
        return self._modules[module]

    def module_existe(self, module: str) -> bool:
        return self._importer(module) is not None

    def existe(self, module: str, nom: str) -> bool:
        mod = self._importer(module)
        if mod is None:
            return False
        return hasattr(mod, nom)

    def charger(self, module: str, nom: str):
        mod = self._importer(module)
        return getattr(mod, nom)
