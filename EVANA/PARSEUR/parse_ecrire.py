from TYPES_CREER.__parseur import *

class Parse_Ecrire:

    def parse_ecrire(self) -> Ecrire:
        token_debut = self.token_courant()
        self.consommer("mots_cles", "ecrire")
        return Ecrire(self.parse_arguments(), token_debut["ligne"])

    def parse_arguments(self) -> list[Expression]:
        self.consommer("PAREN_OUVRANT")
        les_arguments: list[Expression] = []
        if self.token_courant()["type"] != "PAREN_FERMANT":
            les_arguments.append(self.parse_expression())
            while self.token_courant()["type"] == "separateur":
                self.consommer("separateur")
                les_arguments.append(self.parse_expression())

        self.consommer("PAREN_FERMANT")
        return les_arguments
