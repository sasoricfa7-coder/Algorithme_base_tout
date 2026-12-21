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

class lexer_commentaires:

    def commentaire_ligne(self) -> None:
        """Ignore tout jusqu'à la fin de la ligne (#)."""
        while self.index_Error() and self.code_source[self.index] != "\n":
            self.index += 1
        # On ne consomme pas le \n : c'est retour_ligne() qui le fera


    #---------------------------------------------------------------------------------------------
    def commentaire(self) -> None:
        self.index += 1
        ligne_depart = self.ligne
        while (
            self.index_Error() and (self.code_source[self.index] not in self._commentaire)
        ):
            if self.code_source[self.index] == "\n":
                self.ligne += 1

            if self.code_source[self.index] == "\\":
                self.index += 1 #Pour echaper et avoir % dans les commentaires
            self.index += 1
        
        # ✅ Si on n'a PAS trouvé le délimiteur fermant → erreur
        if not self.index_Error():
            self.erreur(
                "Bloc de commentaire jamais fermé // Unclosed comment block 🙈",
                ligne_depart,
            )
        
        # ✅ consommer le % fermant
        self.index += 1
