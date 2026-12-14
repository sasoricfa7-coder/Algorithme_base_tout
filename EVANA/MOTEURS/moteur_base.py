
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
from UTILS.erreur import erreur
from UTILS.utils import sans_accents

class MoteurBase:
    """Interface commune à tous les moteurs externes."""

    nom: str = "base"

    def existe(self, module: str, nom: str) -> bool:
        """Vérifie, avant exécution, que <module>.<nom> existe."""
        raise NotImplementedError

    def charger(self, module: str, nom: str):
        """Renvoie l'objet (fonction ou constante) à appeler."""
        raise NotImplementedError

    def vers_moteur(self, valeur):
        """Convertit une valeur EVANA en valeur du moteur."""
        return valeur

    def depuis_moteur(self, valeur, ligne: int):
        """Convertit une valeur du moteur en valeur EVANA, avec contrôle strict."""
        if valeur is None:
            erreur("Le moteur a renvoyé None : valeur interdite dans EVANA", ligne)
        if isinstance(valeur, bool):
            return valeur
        if isinstance(valeur, int):
            return valeur
        if isinstance(valeur, float):
            if math.isnan(valeur) or math.isinf(valeur):
                erreur(f"Le moteur a renvoyé nan ou inf : valeur interdite dans EVANA", ligne)
            if valeur == 0:
                return 0.0
            return valeur
        if isinstance(valeur, str):
            return valeur
        erreur(
            f"Le moteur a renvoyé un type non supporté ({type(valeur).__name__}) : "
            f"attendu entier, reel, booleen ou chaine",
            ligne,
        )

    def module_existe(self, module: str) -> bool:
        """Vérifie, avant exécution, que le module existe."""
        raise NotImplementedError

    def erreur(self, exception: BaseException, ligne: int, message: str = ""):
        """Transforme une exception du moteur en erreur EVANA (message brut du moteur conservé)."""
        if isinstance(exception, SystemExit) and not message:
            message = (f"Le moteur '{self.nom}' a demandé l'arrêt du programme // "
                       f"The '{self.nom}' engine asked the program to stop")
        elif not message:
            message = f"Erreur du moteur '{self.nom}' // '{self.nom}' engine error"
        erreur(
            message=f"{message} --> {type(exception).__name__} : {exception}",
            ligne=ligne,
        )

    def noms_publics(self, module: str) -> list[str]:
        """Liste les noms publics du module (fonctions + constantes scalaires)."""
        raise NotImplementedError

    def noms_resolus(self, module: str) -> tuple[dict[str, str], dict[str, list[str]]]:
        """Sépare les noms publics en uniques {cle: original} et ambigus {cle: [originaux]}."""
        groupes: dict[str, list[str]] = {}
        for nom in self.noms_publics(module):
            groupes.setdefault(sans_accents(nom), []).append(nom)
        uniques = {cle: originaux[0] for cle, originaux in groupes.items() if len(originaux) == 1}
        ambigus = {cle: originaux for cle, originaux in groupes.items() if len(originaux) > 1}
        return uniques, ambigus
