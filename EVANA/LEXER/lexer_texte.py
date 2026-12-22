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

from UTILS.utils import sans_accents
class lexer_texte:

    def un_seul_caractere(self) -> None:
        ligne_depart: int = self.ligne
        self.index += 1

        if not self.index_Error():
            self.erreur(
                "Fichier terminé brutalement, inspecte la dernière ligne  // File ends abruptly, check the last line 🔍",
            )

        if not self.index_Error(1) or self.code_source[self.index + 1] != "'":
            self.erreur(
                "Entre deux apostrophes '' il faut exactement UN caractère // Between two quotes '' there must be exactly ONE character ✋"
            )

        self.token_append("CARACTERE", self.code_source[self.index], ligne_depart)
        self.index += 2

    #---------------------------------------------------------------------------------------------
    def chaine_caractere(self) -> None:
        ligne_depart: int = self.ligne
        if not self.index_Error():
            self.erreur("Fichier terminé brutalement", ligne_depart)
    
        self.index += 1  # saute le " ouvrant
        morceau: list[str] = []
        a_interpolation = False
    
        while self.index_Error() and self.code_source[self.index] != '"':
            c = self.code_source[self.index]
    
            if c == "\n":
                self.erreur("Chaîne non fermée", ligne_depart)
    
            if c == "\\":
                # Échappement → dans le morceau
                if not self.index_Error(1):
                    self.erreur("Séquence d'échappement incomplète", ligne_depart)
                suivant = self.code_source[self.index + 1]
                match suivant:
                    case "n": morceau.append("\n")
                    case "t": morceau.append("\t")
                    case "r": morceau.append("\r")
                    case "\\": morceau.append("\\")
                    case '"': morceau.append('"')
                    case "'": morceau.append("'")
                    case "$": morceau.append("$")
                    case "%": morceau.append("%")
                    case _:
                        self.erreur(f"Séquence d'échappement inconnue : '\\{suivant}'", ligne_depart)
                self.index += 2
    
            elif c == "$":
                # Début d'interpolation
                if not a_interpolation:
                    # Premier $ : on bascule en mode interpolation
                    a_interpolation = True
                    if morceau:
                        self.token_append("CHAINE_INTERPOLEE_DEBUT", None, ligne_depart)
                        self.token_append("CHAINE_MORCEAU", "".join(morceau), ligne_depart)
                        morceau = []
                    else:
                        self.token_append("CHAINE_INTERPOLEE_DEBUT", None, ligne_depart)
                else:
                    if morceau:
                        self.token_append("CHAINE_MORCEAU", "".join(morceau), ligne_depart)
                        morceau = []
    
                self.token_append("INTERPOLATION_DEBUT", None, ligne_depart)
                self.index += 1  # saute le $
                if not self.index_Error():
                    self.erreur("Interpolation incomplète", ligne_depart)
                suivant = self.code_source[self.index]
    
                if suivant == "{":
                    # ${expr}
                    self.index += 1
                    debut = self.index
                    profondeur = 1
                    while self.index_Error() and profondeur > 0:
                        if self.code_source[self.index] == "{":
                            profondeur += 1
                        elif self.code_source[self.index] == "}":
                            profondeur -= 1
                        if profondeur > 0:
                            self.index += 1
                    if profondeur > 0:
                        self.erreur("Interpolation non fermée : '${' sans '}'", ligne_depart)
                    contenu = self.code_source[debut:self.index]
                    self.index += 1  # saute le }
                    self._sous_lexer_dans(contenu, ligne_depart)
    
                elif suivant.isalpha() or suivant == "_":
                    # $nom ou $nom(...)
                    debut = self.index
                    while (self.index_Error()
                           and (self.code_source[self.index].isalnum() or self.code_source[self.index] == "_")):
                        self.index += 1
                    nom = self.code_source[debut:self.index]
    
                    if self.index_Error() and self.code_source[self.index] == "(":
                        # $nom(...)
                        debut_p = self.index
                        profondeur = 1
                        self.index += 1
                        while self.index_Error() and profondeur > 0:
                            if self.code_source[self.index] == "(":
                                profondeur += 1
                            elif self.code_source[self.index] == ")":
                                profondeur -= 1
                            if profondeur > 0:
                                self.index += 1
                        if profondeur > 0:
                            self.erreur("Parenthèse non fermée dans l'interpolation", ligne_depart)
                        contenu = self.code_source[debut_p:self.index + 1]  # inclut les ()
                        self.index += 1
                        self._sous_lexer_dans(nom + contenu, ligne_depart)

                    elif self.index_Error() and self.code_source[self.index] == "[":
                        debut_c = self.index
                        profondeur = 1
                        self.index += 1
                        while self.index_Error() and profondeur > 0:
                            if self.code_source[self.index] == "[":
                                profondeur += 1
                            elif self.code_source[self.index] == "]":
                                profondeur -= 1
                            if profondeur > 0:
                                self.index += 1
                        if profondeur > 0:
                            self.erreur("Crochet non fermé dans l'interpolation // Unclosed bracket in interpolation 🚫", ligne_depart)
                        contenu = self.code_source[debut_c:self.index + 1]
                        self.index += 1
                        self._sous_lexer_dans(nom + contenu, ligne_depart)

                    else:
                        self.token_append("identifiant", sans_accents(nom), ligne_depart)
    
                else:
                    self.erreur(f"Interpolation invalide : '$' suivi de '{suivant}'", ligne_depart)
    
                self.token_append("INTERPOLATION_FIN", None, ligne_depart)
    
            else:
                morceau.append(c)
                self.index += 1
    
        if not self.index_Error():
            self.erreur("Chaîne non fermée", ligne_depart)
        self.index += 1  # saute le " fermant
    
        if a_interpolation:
            if morceau:
                self.token_append("CHAINE_MORCEAU", "".join(morceau), ligne_depart)
            self.token_append("CHAINE_INTERPOLEE_FIN", None, ligne_depart)
        else:
            self.token_append("CHAINE_CARACTERE", "".join(morceau), ligne_depart)

    def _sous_lexer_dans(self, contenu: str, ligne: int) -> None:
        """Lexe une sous-chaîne et injecte ses tokens (sauf FIN_FICHIER)."""
        from LEXER.lexer import Lexer
        sous = Lexer(le_json=self.le_json, code_source=contenu, _commentaire=self._commentaire)
        for tok in sous.token:
            if tok["type"] == "FIN_FICHIER":
                continue
            self.token_append(tok["type"], tok["valeur"], ligne)
