import random

import eventos
from config import ETNIAS, TAMAÑOS, CASILLAS_POR_ALDEA
from modelo.tablero import Tablero
from modelo.etnia import Etnia, Asentamiento, Tropa
from modelo.jugadores import JugadorHumano, JugadorBot


class Juego:
    """La partida: el tablero, los jugadores y el reloj de turnos."""

    def __init__(self, humanos, tamaño="NORMAL", semilla=None):
        self.humanos = humanos                 # etnias que llevan personas (0, 1 o varias en el mismo ordenador)
        lado, self.max_rondas = TAMAÑOS[tamaño]
        self.tablero = Tablero(lado)
        self.semilla = semilla                 # la misma semilla da la misma isla
        self.jugadores = []
        self.turno = 0                         # sube 1 cada vez que juega un jugador

    @property
    def ronda(self):
        """Una ronda = todos los jugadores han jugado una vez."""
        return self.turno // len(self.jugadores) + 1

    def iniciar_el_juego(self):
        self.tablero.generar_mapa(self.semilla)
        orden = list(self.humanos) + [t for t in ETNIAS if t not in self.humanos]   # las personas juegan primero
        capitales = self._repartir_capitales(len(orden))
        random.shuffle(capitales)
        for tipo, capital in zip(orden, capitales):
            etnia = Etnia(tipo)
            jugador = JugadorHumano(etnia) if tipo in self.humanos else JugadorBot(etnia)
            jugador.juego = self
            self.jugadores.append(jugador)
            Asentamiento(capital, etnia)
            al_lado = next(c for c in self.tablero.vecinas(capital) if c.esta_libre())
            Tropa("Guerrero", etnia, al_lado)          # al lado, para que la aldea pueda entrenar
        self._crear_aldeas_libres()
        eventos.recoger()                      # descarta los avisos de la preparación

    def _repartir_capitales(self, cuantas):
        """Capitales lo más separadas posible: la primera, la llanura más alejada del centro
        de la isla; cada siguiente, la llanura más lejos de todas las anteriores."""
        llanuras = [c for c in self.tablero.todas() if c.tipo == "llanura"
                    and sum(v.esta_libre() for v in self.tablero.vecinas(c)) >= 2]    # con sitio alrededor
        tierra = [c for c in self.tablero.todas() if c.tipo != "agua"]
        cx = sum(c.x for c in tierra) / len(tierra)
        cy = sum(c.y for c in tierra) / len(tierra)
        capitales = [max(llanuras, key=lambda c: (c.x - cx) ** 2 + (c.y - cy) ** 2)]
        while len(capitales) < cuantas:
            capitales.append(max(llanuras, key=lambda c: min(self.tablero.distancia(c, o) for o in capitales)))
        return capitales

    def _crear_aldeas_libres(self):
        """Aldeas neutrales repartidas por la isla (más cuanto más grande es), separadas entre sí."""
        tierra = [c for c in self.tablero.todas() if c.tipo != "agua"]
        total = len(self.jugadores) + len(tierra) // CASILLAS_POR_ALDEA
        llanuras = [c for c in tierra if c.tipo == "llanura" and c.asentamiento is None]
        random.shuffle(llanuras)
        for casilla in llanuras:
            ocupadas = [a.casilla for a in self.aldeas()]
            if len(ocupadas) >= total:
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
        etnia = self.get_jugador_actual().etnia
        etnia.producir_monedas()
        for tropa in etnia.tropas:
            tropa.reiniciar_turno()
        eventos.avisar("turno", etnia=etnia)

    def comprobar_victoria(self):
        """Devuelve el Jugador ganador, o None si la partida sigue.
        Se acaba si queda un solo pueblo, si solo quedan dos y son aliados (ganan juntos)
        o al pasar la última ronda (gana el de más puntos)."""
        vivas = self.etnias_vivas()
        solo_aliadas = len(vivas) == 2 and vivas[0].es_aliada(vivas[1])
        if len(vivas) == 1 or solo_aliadas or self.ronda > self.max_rondas:
            return max(vivas, key=lambda e: e.puntuacion()).jugador
        return None

    def ganadores(self, ganador):
        """Las etnias que ganan: las dos aliadas si solo quedan ellas; si no, solo el ganador."""
        vivas = self.etnias_vivas()
        if len(vivas) == 2 and vivas[0].es_aliada(vivas[1]):
            return vivas
        return [ganador.etnia]

    # ---------- consultas útiles para la interfaz y los bots ----------
    def etnias_vivas(self):
        return [j.etnia for j in self.jugadores if not j.etnia.esta_eliminada()]

    def aldeas(self):
        return [c.asentamiento for c in self.tablero.todas() if c.asentamiento]

    def casillas_para_mover(self, tropa):
        if not tropa.puede_moverse():
            return []
        return self.tablero.casillas_alcanzables(tropa.casilla, tropa.movimiento)

    def objetivos_de(self, tropa):
        vecinas = self.tablero.vecinas(tropa.casilla)
        return [v.tropa for v in vecinas if v.tropa and tropa.puede_atacar(v.tropa)]

    def puede_actuar(self, tropa):
        """¿Le queda algo que hacer este turno (moverse o atacar a alguien)?"""
        return bool(self.casillas_para_mover(tropa) or self.objetivos_de(tropa))
