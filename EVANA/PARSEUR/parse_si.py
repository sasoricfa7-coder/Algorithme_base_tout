from TYPES_CREER.__parseur import *

class Parse_Si:

    def parse_si(self) -> Si:
        token_debut = self.token_courant()
        self.consommer("mots_cles", "si")
        condition: Expression = self.parse_expression()
        self.consommer("mots_cles", "alors")
        alors: list[Instruction] = self.parse_instructions()
        sinon: list[Instruction] = []
        if self.token_courant()["valeur"] == "sinon" :
            self.consommer("mots_cles", "sinon")
            sinon = self.parse_instructions()
        self.consommer("mots_cles", "fin si")
        return Si(condition, alors, sinon, token_debut["ligne"])
