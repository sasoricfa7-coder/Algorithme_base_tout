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

class Interpreteur_Tableaux:

    def lire_tableau(self, tableau: list, indices: list[int], ligne: int = -1, negatifs: bool = False):
        if len(indices) == 1:
            self.verifier_bornes(tableau, indices[0], len(tableau), ligne)
            return tableau[indices[0]]
        elif len(indices) == 2:
            self.verifier_bornes(tableau, indices[0], len(tableau), ligne)
            sous_tableau = tableau[indices[0]]
            self.verifier_bornes(sous_tableau, indices[1], len(sous_tableau), ligne, negatifs)
            return sous_tableau[indices[1]]
        else:
            self.gestion_erreur(f"Tableau : {len(indices)} dimension(s) non supportée(s) (max 2)", ligne)
    
    def ecrire_tableau(self, tableau: list, indices: list[int], valeur, ligne: int = -1, negatifs: bool = False) -> None:
        if len(indices) == 1:
            self.verifier_bornes(tableau, indices[0], len(tableau), ligne)
            tableau[indices[0]] = valeur
        elif len(indices) == 2:
            self.verifier_bornes(tableau, indices[0], len(tableau), ligne)
            sous_tableau = tableau[indices[0]]
            self.verifier_bornes(sous_tableau, indices[1], len(sous_tableau), ligne, negatifs)
            sous_tableau[indices[1]] = valeur
        else:
            self.gestion_erreur(f"Tableau : {len(indices)} dimension(s) non supportée(s) (max 2)", ligne)
    
    def verifier_bornes(self, tableau: list, indice: int, taille: int, ligne: int = -1, negatifs: bool = False) -> None:
        if negatifs:
            if indice < -taille or indice >= taille:
                self.gestion_erreur(f"Indice {indice} hors bornes à l'exécution : valeurs permises {-taille} à {taille - 1} (taille : {taille}) // Index {indice} out of range at runtime: allowed {-taille} to {taille - 1} (size: {taille}) 🚫", ligne)
        elif indice < 0 or indice >= taille:
            self.gestion_erreur(f"Indice {indice} hors bornes à l'exécution (taille : {taille})", ligne)

    def copie_profonde(self, tableau: list) -> list:
        """Copie profonde d'un tableau 1D ou 2D."""
        if tableau and isinstance(tableau[0], list):
            return [ligne.copy() for ligne in tableau]  # 2D
        return tableau.copy()  # 1D

    def tableau_trop_grand(self, nom: str, nbr_case: int, ligne: int) -> None:
        if isinstance(nbr_case, bool) or not isinstance(nbr_case, int) or nbr_case <= 0:
            self.gestion_erreur(f"La dimension du tableau '{nom}' doit être un entier strictement positif // Array dimension must be a positive integer", ligne)

        if nbr_case > 10_000_000 :
            self.gestion_erreur(f"Le tableau '{nom}' est trop grand (maximum 10 000 000 cases) // Array too large", ligne)

