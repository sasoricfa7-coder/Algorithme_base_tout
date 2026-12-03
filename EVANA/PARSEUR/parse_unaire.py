from TYPES_CREER.__parseur import *

class Parse_Unaire:

    def parse_unaire(self) -> Expression:
        token_debut = self.token_courant()
        if  self.token_courant()["type"] == "operateurs_arihmetiques" and self.token_courant()["valeur"] in ("+", "-") :
            operateur: str = self.token_courant()["valeur"]
            self.consommer("operateurs_arihmetiques")
            operande: Expression = self.parse_unaire()
            return OperationUnaire(operateur, operande, token_debut["ligne"])
        return self.parse_puissance()
