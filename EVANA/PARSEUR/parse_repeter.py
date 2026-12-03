from TYPES_CREER.__parseur import *

class Parse_Repeter:

    def parse_repeter(self) -> Repeter:
        token_debut = self.token_courant()
        self.consommer("mots_cles", "repeter")
        corps: list[Instruction] = self.parse_instructions()
        self.consommer("mots_cles", "jusqu'a")
        condition: Expression = self.parse_expression()
        return Repeter(corps, condition, token_debut["ligne"])

