from TYPES_CREER.__parseur import *

class Parse_Pour:

    def parse_pour(self) -> Pour:
        token_debut = self.token_courant()
        self.consommer("mots_cles", "pour")
        indice: str = self.token_courant()["valeur"]
        self.consommer("identifiant")
        self.consommer("operateurs_affectation")
        debut: Expression = self.parse_expression()
        self.consommer("identifiant", "a")
        fin: Expression = self.parse_expression()
        self.consommer("mots_cles", "pas")
        pas: Expression = self.parse_expression()
        self.consommer("mots_cles", "faire")
        corps: list[Instruction] = self.parse_instructions()
        self.consommer("mots_cles", "fin pour")
        return Pour(Identifiant(indice, token_debut["ligne"]), debut, fin, pas, corps, token_debut["ligne"])
