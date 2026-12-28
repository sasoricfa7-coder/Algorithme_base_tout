from .natif_base import Native, leve_erreur
from datetime import date, datetime

def _date()->str:
    jj = date.today()
    return (jj.strftime("%d/%m/%Y"))

def _horaire()->str:
    jj = datetime.now()
    return (jj.strftime("%H:%M:%S"))

BIBLIOTHEQUE_HORAIRE: dict[str, Native] = {
    "date":    Native((), "rien", _date),
    "horaire":    Native((), "rien", _horaire),
}
