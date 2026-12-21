# EVANA - pseudo-code algorithmique en français
# Copyright (C) 2026 SASORI
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as
# published by the Free Software Foundation, either version 3 of the
# License, or (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

from dataclasses import dataclass, field
from SEMANTIQUE.symbole import Symbole
from UTILS.erreur import erreur

@dataclass
class TableSymboles:
    pile: list[dict[str, Symbole]] = field(default_factory=list)
    noms_globaux: set[str] = field(default_factory=set)
    noms_ambigus: dict[str, tuple[str, list[str]]] = field(default_factory=dict)
    noms_moteurs: dict[str, str] = field(default_factory=dict)  # nom EVANA → module d'origine

    def entrer_portee(self) -> None:
        self.pile.append({})

    def sortir_portee(self) -> None:
        portee_actuelle: dict = self.pile[-1]

        for nom, symbole in portee_actuelle.items():
            if symbole.nature == "variable" and symbole.est_lu and not symbole.est_consomme:
                self.erreur(f"La variable '{nom}' est lue mais sa valeur n'est jamais exploitée 🚫", symbole.ligne)
        
            if not symbole.est_utilise and symbole.nature in ("variable", "constante", "tableau", "fonction", "procedure", "liste"):

                match symbole.nature:
                    case "variable": vrai_nom = "La variable"
                    case "constante": vrai_nom = "La constante"
                    case "tableau": vrai_nom = "Le tableau"
                    case "fonction": vrai_nom = "La fonction"
                    case "procedure": vrai_nom = "La procedure"
                    case "liste": vrai_nom = "La liste"
                    case _ : vrai_nom = symbole.nature
                self.erreur(f"{vrai_nom}  '{nom}' est déclaré mais jamais utilisé 🚫", symbole.ligne)
        self.pile.pop()

    def declarer(self, nom: str, symbole: Symbole) -> None:
        if nom == "racine":
            self.erreur("Le nom 'racine' est réservé par le langage pour la fonction racine carrée 🚫", symbole.ligne)
        if nom == "sqrt":
            self.erreur("Le nom 'sqrt' est réservé par le langage pour la fonction racine carrée 🚫", symbole.ligne)
        if "." in nom:
            self.erreur(f"Le point est réservé aux noms de module : '{nom}' est interdit comme nom de donnée 🚫", symbole.ligne)
        if nom in self.pile[-1]:
            self.erreur(f"Le symbole '{nom}' est déjà déclaré dans cette portée 🚫", symbole.ligne)

        if symbole.nature in ("fonction", "procedure") or len(self.pile) == 1:
            if nom in self.noms_moteurs:
                self.erreur(
                    f"Le nom '{nom}' est déjà pris par le module '{self.noms_moteurs[nom]}' (ligne de moteur). "
                    f"Utilisez 'depuis {self.noms_moteurs[nom]} inclure <noms>' ou renommez votre donnée 🚫 // "
                    f"Name '{nom}' is already taken by module '{self.noms_moteurs[nom]}'",
                    symbole.ligne,
                )
            if nom in self.noms_globaux:
                self.erreur(f"Le symbole global '{nom}' est déjà déclaré 🚫 : NB: aucune donnée ne doit avoir le nom de votre algorithme.", symbole.ligne)
            self.noms_globaux.add(nom)

        self.pile[-1][nom] = symbole

    def est_declare(self, nom: str) -> bool:
        """Vrai si `nom` est une donnée déclarée dans une portée (variable locale, paramètre…)."""
        return any(nom in portee for portee in self.pile)

    def rechercher(self, nom: str, ligne: int = -1) -> Symbole:
        for portee in reversed(self.pile):
            if nom in portee:
                return portee[nom]
        if nom in self.noms_ambigus:
            module, originaux = self.noms_ambigus[nom]
            self.erreur(
                f"Le nom '{nom}' est ambigu dans le module '{module}' ({', '.join(originaux)}) : "
                f"utilisez 'depuis {module} inclure <nom exact> alias <autre nom>' // "
                f"Name '{nom}' is ambiguous in module '{module}': use "
                f"'depuis {module} inclure <exact name> alias <other name>' 🚫",
                ligne,
            )
        self.erreur(f"Le symbole '{nom}' n'est pas déclaré 🚫", ligne)

    def erreur(self, message: str ="", ligne: int = -1) -> None:
        message = f"Analyseur_semantique → {message}"
        erreur(message, ligne)
