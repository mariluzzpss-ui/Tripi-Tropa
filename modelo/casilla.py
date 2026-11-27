from config import CAMINABLES


class Casilla:
    """Una casilla del tablero. Tipos: llanura, bosque, montaña, agua."""

    def __init__(self, x, y, tipo="llanura"):
        self.x = x
        self.y = y
        self.tipo = tipo
        self.tropa = None            # 0..1 tropa encima
        self.asentamiento = None     # 0..1 asentamiento

    def esta_libre(self):
        """Se puede pisar y no hay ninguna tropa."""
        return self.tipo in CAMINABLES and self.tropa is None
