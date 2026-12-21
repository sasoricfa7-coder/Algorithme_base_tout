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
from TYPES_CREER.__lexer import Token, Langage

#Methodes
from LEXER.lexer_base import lexer_base
from LEXER.lexer_alpha_numerique import lexer_alpha_numerique
from LEXER.lexer_commentaires import lexer_commentaires
from LEXER.lexer_symboles import lexer_symboles
from LEXER.lexer_texte import lexer_texte

@dataclass
class Lexer(
    lexer_base,
    lexer_alpha_numerique,
    lexer_commentaires,
    lexer_symboles,
    lexer_texte,
):
    le_json: Langage
    code_source: str
    _commentaire: list[str]

    token: list[Token] = field(default_factory=list)
    ligne: int = 1
    index: int = 0
    cas_symbole: list[str] = field(default_factory=lambda: ["=", "<", ">", "+", "-", "*", "/", "^", "←", ":", ","])

    def __post_init__(self):
        self.orchestreur()

