import eventos
from config import TROPAS, NIVEL_MAXIMO, COSTE_MEJORA
from modelo.tropa import Tropa


class Asentamiento:
    """Una aldea. etnia = None significa que es neutral y se puede capturar."""

    def __init__(self, casilla, etnia=None, nivel=1):
        self.casilla = casilla
        self.etnia = etnia
        self.nivel = nivel
        casilla.asentamiento = self
        if etnia:
            etnia.asentamientos.append(self)

    def producir_trufas(self):
        return self.nivel + 1

    def coste_mejora(self):
        return COSTE_MEJORA * self.nivel

    def mejorar(self):
        if self.etnia is None or self.nivel >= NIVEL_MAXIMO:
            return False
        if not self.etnia.gastar_trufas(self.coste_mejora()):
            return False
        self.nivel += 1
        eventos.avisar("mejora", asentamiento=self)
        return True

    def capturar(self, etnia):
        anterior = self.etnia
        if anterior:
            anterior.asentamientos.remove(self)
        self.etnia = etnia
        etnia.asentamientos.append(self)
        eventos.avisar("captura", asentamiento=self, anterior=anterior)
        if anterior and anterior.esta_eliminada():   # sin aldeas, su tropa desaparece
            for tropa in list(anterior.tropas):
                tropa.morir()
            eventos.avisar("eliminada", etnia=anterior)

    def entrenar_tropa(self, tipo):
        """Crea una tropa en la aldea. Devuelve None si no se puede."""
        datos = TROPAS[tipo]
        if self.etnia is None or not self.casilla.esta_libre() or self.nivel < datos["nivel"]:
            return None
        if not self.etnia.gastar_trufas(datos["coste"]):
            return None
        tropa = Tropa(tipo, self.etnia, self.casilla)
        tropa.ha_hecho_algo = True                   # no actúa el turno en que nace
        eventos.avisar("entrenar", tropa=tropa)
        return tropa
