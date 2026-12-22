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

class lexer_symboles:

    #---------------------------------------------------------------------------------------------
    def parenthese(self) -> None:
        type_: str = "PAREN_OUVRANT" if self.code_source[self.index] == "(" else "PAREN_FERMANT"
        self.token_append(type_, self.code_source[self.index])
        self.index += 1

    def crochet(self) -> None:
        type_: str = "CROCHET_OUVRANT" if self.code_source[self.index] == "[" else "CROCHET_FERMANT"
        self.token_append(type_, self.code_source[self.index])
        self.index += 1

    #---------------------------------------------------------------------------------------------
    def symbole(self) -> None:
        index_depart: int = self.index
        valeur_un: str = self.code_source[self.index]
        self.index += 1
    
        if self.index_Error():
            valeur_deux: str = valeur_un + self.code_source[self.index]
            valide, type_ = self.verificateur(valeur_deux)
            if valide:
                self.index += 1
                self.token_append(type_, valeur_deux)
                return
    
            # ✅ Pour tester un symbole à 3 caractères, il faut avancer l'index
            self.index += 1
            if self.index_Error():
                valeur_trois: str = valeur_deux + self.code_source[self.index]
                valide, type_ = self.verificateur(valeur_trois)
                if valide:
                    self.index += 1
                    self.token_append(type_, self.le_json["normalisation"][valeur_trois])
                    return
    
        # fallback 1 caractère
        self.index = index_depart + 1
        valide, type_ = self.verificateur(valeur_un)
        if not valide:
            self.erreur(
                f"Symbole non reconnu : '{valeur_un}' // Unrecognized symbol: '{valeur_un}' ❓"
            )
        self.token_append(type_, valeur_un)

    #---------------------------------------------------------------------------------------------
    def verificateur(self, valeur: str) -> None:
        valide: bool = True
        type_: str = "identifiant"
        if valeur in self.le_json["mots_cles"]:
            type_ = "mots_cles"
        elif valeur in self.le_json["operateurs_logiques"]:
            type_ = "operateurs_logiques"
        elif valeur in self.le_json["operateurs_comparaison"]:
            type_ = "operateurs_comparaison"
        elif valeur in self.le_json["operateurs_arihmetiques"]:
            type_ = "operateurs_arihmetiques"
        elif valeur in self.le_json["valeur_booleen"]:
            type_ = "valeur_booleen"
        elif valeur in self.le_json["operateurs_affectation"]:
            type_ = "operateurs_affectation"
        elif valeur in self.le_json["separateur"]:
            type_ = "separateur"
        elif valeur in self.le_json["declaration_type"]:
            type_ = "declaration_type"
        else:
            valide = False
        return valide, type_

    #---------------------------------------------------------------------------------------------
