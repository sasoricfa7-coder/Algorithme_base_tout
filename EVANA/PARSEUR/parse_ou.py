from TYPES_CREER.__parseur import *

class Parse_Ou_Expr:

    def parse_ou_expr(self) :
        token_debut = self.token_courant()
        gauche: Expression = self.parse_et_expr()
        
        while self.token_courant()["type"] == "operateurs_logiques" and self.token_courant()["valeur"] == "ou" :
            operateur: str = self.token_courant()["valeur"]
            self.consommer("operateurs_logiques", "ou") # je veux rester coherent
            droite: Expression = self.parse_et_expr()
            gauche = OperationBinaire(operateur, gauche, droite, token_debut["ligne"])

        return gauche
