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

from UTILS.erreur import aide_remonter

class lexer_base:

    def index_Error(self, L: int = 0) -> bool:
        if self.index + L < len(self.code_source):
            return True
        return False

    #---------------------------------------------------------------------------------------------
    def espace(self) -> None:
        self.index += 1

    #---------------------------------------------------------------------------------------------
    def retour_ligne(self) -> None:
        self.ligne += 1
        self.index += 1

    def erreur(self, message: str = "", ligne_depart: int = -1) -> None:
        if ligne_depart == -1:
            ligne_depart = self.ligne
        
        aide_remonter(
            self.index,
            self.code_source,
            ligne_depart,
            f"LEXER --> {message}",
        )

    def token_append(
        self,
        type_: str,
        valeur: str | int | float | None,
        ligne_depart: int = -1,
        valeur_original: str = "",
    ) -> None:
        if ligne_depart == -1:
            ligne_depart = self.ligne
        self.token.append({
            "type" : type_,
            "valeur" : valeur,
            "ligne" : ligne_depart,
            "valeur_original": valeur_original,
        })

    def orchestreur(self) -> None:
        while self.index < len(self.code_source):
            caractere: str = self.code_source[self.index]

            if caractere in (" ", "\t"):
                self.espace()

            elif caractere == "\n":
                self.retour_ligne()

            elif caractere == "%":
                self.commentaire()

            elif caractere == "#":
                self.commentaire_ligne()

            elif caractere == "'":
                self.un_seul_caractere()

            elif caractere == '"':
                self.chaine_caractere()

            elif caractere in ("(", ")"):
                self.parenthese()

            elif caractere in ("[", "]"):
                self.crochet()

            elif caractere.isdigit():
                self.numerique()

            elif caractere in self.cas_symbole:
                self.symbole()

            elif caractere.isalpha() or caractere == "_":
                self.alpha()

            else:
                self.erreur(
                    f"Terme non pris en charge : '{caractere}' // Unsupported token: '{caractere}' 🚫",
                )

        self.token_append("FIN_FICHIER", None)

