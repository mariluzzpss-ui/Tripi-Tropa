import random

from config import TROPAS, NIVEL_MAXIMO
from modelo.jugador import Jugador


class JugadorBot(Jugador):
    """Un jugador controlado por el ordenador.

    Cada llamada a jugar_turno() hace UNA acción (así la vista puede animarla).
    Orden de prioridades: mover/atacar tropas -> mejorar aldeas -> entrenar tropas.
    """

    pausa = 0.2

    def __init__(self, etnia):
        super().__init__(etnia)
        self.ultimo_turno = -1

    def jugar_turno(self):
        if self.ultimo_turno != self.juego.turno:        # primera llamada del turno
            self.ultimo_turno = self.juego.turno
            self._diplomacia()
            return False
        hizo_algo = self._mover_tropas() or self._mejorar() or self._entrenar()
        return not hizo_algo

    def aceptar_alianza(self, etnia):
        """Acepta si el que pregunta no es demasiado débil (y a veces dice que no)."""
        es_fuerte = etnia.puntuacion() >= self.etnia.puntuacion() * 0.7
        return es_fuerte and random.random() < 0.6

    # ---------- diplomacia ----------
    def _diplomacia(self):
        for aliada in list(self.etnia.aliadas):
            if random.random() < 0.04:                    # ¡a veces traiciona!
                self.etnia.romper_alianza(aliada)
        if self.juego.ronda < 2:
            return
        candidatas = [e for e in self.juego.etnias_vivas()
                      if e is not self.etnia and not self.etnia.es_aliada(e)]
        if candidatas and random.random() < 0.15:
            self.solicitar_alianza(random.choice(candidatas))

    # ---------- tropas ----------
    def _mover_tropas(self):
        for tropa in list(self.etnia.tropas):
            if tropa.ha_hecho_algo:
                continue
            if self._atacar(tropa) or self._avanzar(tropa):
                return True
            tropa.ha_hecho_algo = True                    # nada útil que hacer: se queda quieta
        return False

    def _atacar(self, tropa):
        buenos = [o for o in self.juego.objetivos_de(tropa) if self._compensa(tropa, o)]
        if not buenos:
            return False
        tropa.atacar(min(buenos, key=lambda o: o.vida))   # el más débil primero
        return True

    def _compensa(self, tropa, objetivo):
        """Ataca si lo mata o si sobrevive al contraataque."""
        golpe = max(1, tropa.daño - objetivo.defensa_total())
        respuesta = max(1, objetivo.daño - tropa.defensa_total())
        return golpe >= objetivo.vida or tropa.vida > respuesta

    def _avanzar(self, tropa):
        tablero = self.juego.tablero
        destinos = tablero.casillas_alcanzables(tropa.casilla, tropa.movimiento)
        meta = self._elegir_meta(tropa)
        if not destinos or meta is None:
            return False
        pasos = tablero.mapa_de_distancias(meta)          # pasos que faltan hasta la meta
        mejor = min(destinos, key=lambda c: pasos.get(c, 99))
        if pasos.get(mejor, 99) >= pasos.get(tropa.casilla, 99):
            return False
        tropa.moverse(mejor)
        return True

    def _elegir_meta(self, tropa):
        """La aldea ajena o la tropa enemiga más cercana (se prefieren las aldeas)."""
        metas = []
        for aldea in self.juego.aldeas():
            if aldea.etnia is not self.etnia and not self.etnia.es_aliada(aldea.etnia):
                metas.append((aldea.casilla, -2))
        for etnia in self.juego.etnias_vivas():
            if etnia is not self.etnia and not self.etnia.es_aliada(etnia):
                metas += [(t.casilla, 0) for t in etnia.tropas]
        if not metas:
            return None
        lejos = self.juego.tablero.mapa_de_distancias(tropa.casilla)
        return min(metas, key=lambda m: lejos.get(m[0], 99) + m[1])[0]

    # ---------- economía ----------
    def _mejorar(self):
        if len(self.etnia.tropas) < 3:                    # primero un pequeño ejército
            return False
        for aldea in self.etnia.asentamientos:
            if aldea.nivel < NIVEL_MAXIMO and self.etnia.trufas >= aldea.coste_mejora():
                return aldea.mejorar()
        return False

    def _entrenar(self):
        if len(self.etnia.tropas) >= 6 + 4 * len(self.etnia.asentamientos):
            return False
        for aldea in self.etnia.asentamientos:
            if not aldea.casilla.esta_libre():
                continue
            posibles = [tipo for tipo, d in TROPAS.items()
                        if d["nivel"] <= aldea.nivel and d["coste"] <= self.etnia.trufas]
            if posibles:
                elegida = posibles[-1] if random.random() < 0.5 else random.choice(posibles)
                aldea.entrenar_tropa(elegida)
                return True
        return False
