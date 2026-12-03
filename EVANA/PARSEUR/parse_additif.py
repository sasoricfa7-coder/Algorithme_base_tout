from TYPES_CREER.__parseur import *

class Parse_Additif:

    def parse_additif(self) -> Expression:
        token_debut = self.token_courant()
        gauche: Expression = self.parse_multiplicatif()
        while  self.token_courant()["type"] == "operateurs_arihmetiques" and self.token_courant()["valeur"] in ("+", "-") :
            operateur: str = self.token_courant()["valeur"]
            self.consommer("operateurs_arihmetiques")
            droite: Expression = self.parse_multiplicatif()
            gauche = OperationBinaire(operateur, gauche, droite, token_debut["ligne"])
        return gauche
        
