from abc import ABC, abstractmethod


class Jugador(ABC):
    """Quien controla una etnia. Puede ser una persona o un bot."""

    pausa = 0   # segundos de espera entre una llamada a jugar_turno y la siguiente

    def __init__(self, etnia):
        self.etnia = etnia
        etnia.jugador = self
        self.juego = None            # lo rellena Juego al crear la partida

    @abstractmethod
    def jugar_turno(self):
        """Se llama una y otra vez durante el turno. Devuelve True cuando el turno ha terminado."""

    @abstractmethod
    def aceptar_alianza(self, etnia):
        """Decide si acepta la alianza que le propone otra etnia."""

    def solicitar_alianza(self, etnia):
        """Propone una alianza a otra etnia. Devuelve si la aceptó."""
        if etnia.esta_eliminada() or self.etnia.es_aliada(etnia):
            return False
        if not etnia.jugador.aceptar_alianza(self.etnia):
            return False
        self.etnia.formar_alianza(etnia)
        return True
