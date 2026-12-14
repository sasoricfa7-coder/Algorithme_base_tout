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

from TYPES_CREER.__lexer import MAX
from UTILS.utils import sans_accents

class lexer_alpha_numerique:

    def alpha(self) -> None:
        depart_index: int = self.index

        table: dict[str, tuple[str, str]] = self.le_json["table_mots"]

        meilleur_fin_i: int = self.index
        meilleur_type: str = "identifiant"
        meilleur_valeur: str = ""

        temp_i: int = self.index
        mots: list[str] = []

        while len(mots) < MAX:
            mot: str = ""
            # ✅ Correction ici : on vérifie temp_i directement
            while (temp_i < len(self.code_source)
                   and (self.code_source[temp_i].isalnum() or self.code_source[temp_i] in ("_", ".", "'"))):
                if (self.code_source[temp_i] == "."
                        and (temp_i + 1 >= len(self.code_source)
                             or not (self.code_source[temp_i + 1].isalnum()
                                     or self.code_source[temp_i + 1] == "_"))):
                    self.erreur(
                        "Le point en fin de nom d'une donnée est interdite '.'"
                    )
                    
                mot += self.code_source[temp_i]
                temp_i += 1

            if mot == "":
                break

            mots.append(mot)
            valeur_original: str = " ".join(mots)
            candidat_norm: str = sans_accents(" ".join(mots))

            if candidat_norm in table:
                meilleur_fin_i = temp_i
                meilleur_type, meilleur_valeur = table[candidat_norm]

            debut_esp: int = temp_i
            # ✅ Correction ici aussi
            while (temp_i < len(self.code_source)
                   and self.code_source[temp_i] in (" ", "\t")):
                temp_i += 1

            if temp_i == debut_esp:
                break

        if not mots:
            self.erreur("Erreur interne : aucun mot trouvé dans alpha()")
            return

        if meilleur_type == "identifiant":
            mot_brut: str = mots[0]
            valeur_original: str = mot_brut
            valeur: str = sans_accents(mot_brut)
            meilleur_fin_i = depart_index + len(mot_brut)
            if "'" in mot_brut:
                self.erreur(
                    "A part les mots clés du langage, ' est interdit dans un nom."
                )
        else:
            valeur = meilleur_valeur
            valeur_original = self.code_source[depart_index:meilleur_fin_i].strip()

        self.token_append(
            type_=meilleur_type,
            valeur=valeur,
            valeur_original=valeur_original,
        )
        self.index = meilleur_fin_i

    #---------------------------------------------------------------------------------------------
    def numerique(self) -> None:
        depart: int = self.index
        point_utiliser: bool = False

        while (
                self.index_Error()
               and (
                    self.code_source[self.index].isdigit() 
                    or self.code_source[self.index] == "_" 
                    or (
                        self.code_source[self.index] == "." 
                        and not point_utiliser
                        )
                    )
               and self.code_source[self.index] != "\n"):
            if self.code_source[self.index] == "_":
                self.index += 1
                continue
            if self.code_source[self.index] == ".":
                point_utiliser = True
            self.index += 1

        if not self.code_source[self.index - 1].isdigit():
            self.erreur(
                "Les nombres doivent être des entiers ou réels sur une seule ligne // Numbers must be integers or reals on a single line 🔢",
            )

        try:
            valeur = int(self.code_source[depart:self.index]) if not point_utiliser else float(self.code_source[depart:self.index])
            
        except Exception as e:
            self.erreur(
                "Le nombre est mal former",
            )
        self.token_append("NOMBRE", valeur)
