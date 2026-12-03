from TYPES_CREER.__parseur import *

class Parse_Tant_Que:

    def parse_tant_que(self) -> TantQue:
        token_debut = self.token_courant()
        self.consommer("mots_cles", "tant que")
        condition: Expression = self.parse_expression()
        self.consommer("mots_cles","faire")
        corps: list[Instruction] = self.parse_instructions()
        self.consommer("mots_cles", "fin tant que")
        return TantQue(condition, corps, token_debut["ligne"])
