from TYPES_CREER.__parseur import *

class Parse_Multiplicatif:

    def parse_multiplicatif(self) -> Expression:
        token_debut = self.token_courant()
        gauche: Expression = self.parse_unaire()
        while  self.token_courant()["type"] == "operateurs_arihmetiques" and self.token_courant()["valeur"] in ("*", "/", "mod", "div") :
            operateur: str = self.token_courant()["valeur"]
            self.consommer("operateurs_arihmetiques")
            droite: Expression = self.parse_unaire()
            gauche = OperationBinaire(operateur, gauche, droite, token_debut["ligne"])
        return gauche
