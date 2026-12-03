from TYPES_CREER.__parseur import *

class Parse_Puissance:

    def parse_puissance(self) -> Expression:
        token_debut = self.token_courant()
        gauche: Expression = self.parse_primaire()
        if  self.token_courant()["type"] == "operateurs_arihmetiques" and self.token_courant()["valeur"] == "^" :
            operateur: str = str(self.token_courant()["valeur"])
            self.consommer("operateurs_arihmetiques", "^")
            droite: Expression = self.parse_unaire()  # exposant : accepte 2^-1, récursion à droite
            return OperationBinaire(operateur, gauche, droite, token_debut["ligne"])
        return gauche
