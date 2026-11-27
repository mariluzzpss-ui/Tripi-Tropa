"""El modelo 'avisa' de lo que ocurre y la vista lo recoge para hacer animaciones.

Así la lógica del juego no necesita saber nada de pygame ni de dibujos.
"""

_cola = []


def avisar(tipo, **datos):
    _cola.append((tipo, datos))


def recoger():
    """Devuelve todos los avisos pendientes y vacía la cola."""
    avisos = list(_cola)
    _cola.clear()
    return avisos
