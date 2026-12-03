from TYPES_CREER.__parseur import *

class Parse_Non_Expr:

    def parse_non_expr(self) -> Expression:
        token_debut = self.token_courant()
        if  self.token_courant()["type"] == "operateurs_logiques" and self.token_courant()["valeur"] == "non" :
            self.consommer("operateurs_logiques", "non")
            operande: Expression = self.parse_non_expr()
            return OperationUnaire("non", operande, token_debut["ligne"])
        return self.parse_comparaison()
