import eventos
from config import TRUFAS_INICIALES


class Etnia:
    """Una tribu: tiene trufas, tropas, asentamientos y aliadas."""

    def __init__(self, tipo):
        self.tipo = tipo
        self.trufas = TRUFAS_INICIALES
        self.tropas = []
        self.asentamientos = []
        self.aliadas = []
        self.jugador = None      # el Jugador que la controla

    def producir_trufas(self):
        ganadas = sum(a.producir_trufas() for a in self.asentamientos)
        self.trufas += ganadas
        eventos.avisar("trufas", etnia=self, cantidad=ganadas)

    def gastar_trufas(self, cantidad):
        """Gasta trufas si hay suficientes. Devuelve si se pudo."""
        if self.trufas < cantidad:
            return False
        self.trufas -= cantidad
        return True

    def es_aliada(self, otra):
        return otra in self.aliadas

    def formar_alianza(self, otra):
        if otra not in self.aliadas:
            self.aliadas.append(otra)
            otra.aliadas.append(self)
            eventos.avisar("alianza", a=self, b=otra)

    def romper_alianza(self, otra):
        if otra in self.aliadas:
            self.aliadas.remove(otra)
            otra.aliadas.remove(self)
            eventos.avisar("ruptura", a=self, b=otra)

    def esta_eliminada(self):
        return len(self.asentamientos) == 0

    def puntuacion(self):
        """Sirve para desempatar al acabar las rondas y para que los bots decidan."""
        return 3 * sum(a.nivel for a in self.asentamientos) + len(self.tropas)
