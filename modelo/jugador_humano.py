from modelo.jugador import Jugador


class JugadorHumano(Jugador):
    """Juega con el ratón desde la interfaz; el turno acaba al pulsar 'Terminar turno'."""

    def __init__(self, etnia):
        super().__init__(etnia)
        self.turno_terminado = False
        self.preguntar = None        # función de la interfaz que enseña el cuadro Sí/No

    def jugar_turno(self):
        terminado = self.turno_terminado
        self.turno_terminado = False
        return terminado

    def aceptar_alianza(self, etnia):
        if self.preguntar is None:
            return False
        return self.preguntar(etnia)
