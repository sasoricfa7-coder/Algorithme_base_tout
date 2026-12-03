from TYPES_CREER.__parseur import *

class Parse_Affectation:

    def parse_affectation(self) -> Affectation:
        token_debut = self.token_courant()
        nom: str = self.token_courant()["valeur"]
        self.consommer("identifiant")
        self.consommer("operateurs_affectation")
        retour: Expression = self.parse_expression()
        return Affectation(Identifiant(nom, token_debut["ligne"]), retour, token_debut["ligne"])

