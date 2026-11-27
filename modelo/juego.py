import random

import eventos
from config import TAMAÑO_MAPA, ETNIAS, MAX_RONDAS, ALDEAS_LIBRES
from modelo.tablero import Tablero
from modelo.etnia import Etnia
from modelo.asentamiento import Asentamiento
from modelo.tropa import Tropa
from modelo.jugador_humano import JugadorHumano
from modelo.jugador_bot import JugadorBot


class Juego:
    """La partida: el tablero, los jugadores y el reloj de turnos."""

    def __init__(self, tipo_humano):
        self.tipo_humano = tipo_humano        # etnia que elige la persona
        self.tablero = Tablero(TAMAÑO_MAPA)
        self.jugadores = []
        self.turno = 0                         # sube 1 cada vez que juega un jugador

    @property
    def ronda(self):
        """Una ronda = todos los jugadores han jugado una vez."""
        return self.turno // len(self.jugadores) + 1

    def iniciar_el_juego(self):
        self.tablero.generar_mapa()
        n = TAMAÑO_MAPA
        cerca, lejos = round(n * 0.2), n - 1 - round(n * 0.2)
        esquinas = [(cerca, cerca), (lejos, cerca), (cerca, lejos), (lejos, lejos)]
        random.shuffle(esquinas)
        orden = [self.tipo_humano] + [t for t in ETNIAS if t != self.tipo_humano]
        for tipo, (x, y) in zip(orden, esquinas):
            etnia = Etnia(tipo)
            jugador = JugadorHumano(etnia) if tipo == self.tipo_humano else JugadorBot(etnia)
            jugador.juego = self
            self.jugadores.append(jugador)
            capital = self._llanura_mas_cercana(x, y)
            Asentamiento(capital, etnia)
            Tropa("Guerrero", etnia, capital)
        self._crear_aldeas_libres()
        eventos.recoger()                      # descarta los avisos de la preparación

    def _llanura_mas_cercana(self, x, y):
        libres = [c for c in self.tablero.todas() if c.tipo == "llanura" and c.asentamiento is None]
        return min(libres, key=lambda c: (c.x - x) ** 2 + (c.y - y) ** 2)

    def _crear_aldeas_libres(self):
        llanuras = [c for c in self.tablero.todas() if c.tipo == "llanura" and c.asentamiento is None]
        random.shuffle(llanuras)
        for casilla in llanuras:
            ocupadas = [a.casilla for a in self.aldeas()]
            if len(ocupadas) >= len(self.jugadores) + ALDEAS_LIBRES:
                break
            if all(self.tablero.distancia(casilla, o) >= 3 for o in ocupadas):
                Asentamiento(casilla)

    # ---------- turnos ----------
    def get_jugador_actual(self):
        return self.jugadores[self.turno % len(self.jugadores)]

    def siguiente_turno(self):
        self.turno += 1
        while self.get_jugador_actual().etnia.esta_eliminada():
            self.turno += 1
        self._romper_alianzas_si_solo_quedan_aliadas()
        etnia = self.get_jugador_actual().etnia
        etnia.producir_trufas()
        for tropa in etnia.tropas:
            tropa.reiniciar_turno()
        eventos.avisar("turno", etnia=etnia)

    def _romper_alianzas_si_solo_quedan_aliadas(self):
        """Solo puede quedar uno: si todas las vivas son aliadas, la alianza se rompe."""
        vivas = self.etnias_vivas()
        if len(vivas) > 1 and all(a.es_aliada(b) for a in vivas for b in vivas if a is not b):
            for etnia in vivas:
                for aliada in list(etnia.aliadas):
                    etnia.romper_alianza(aliada)
            eventos.avisar("solo_uno")

    def comprobar_victoria(self):
        """Devuelve el Jugador ganador, o None si la partida sigue."""
        vivas = self.etnias_vivas()
        if len(vivas) == 1:
            return vivas[0].jugador
        if self.ronda > MAX_RONDAS:
            return max(vivas, key=lambda e: e.puntuacion()).jugador
        return None

    # ---------- consultas útiles para la interfaz y los bots ----------
    def etnias_vivas(self):
        return [j.etnia for j in self.jugadores if not j.etnia.esta_eliminada()]

    def aldeas(self):
        return [c.asentamiento for c in self.tablero.todas() if c.asentamiento]

    def casillas_para_mover(self, tropa):
        if tropa.ha_hecho_algo:
            return []
        return self.tablero.casillas_alcanzables(tropa.casilla, tropa.movimiento)

    def objetivos_de(self, tropa):
        vecinas = self.tablero.vecinas(tropa.casilla)
        return [v.tropa for v in vecinas if v.tropa and tropa.puede_atacar(v.tropa)]
