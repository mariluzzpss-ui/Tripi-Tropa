import random
from abc import ABC, abstractmethod

from config import TROPAS, NIVEL_MAXIMO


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

    def motivo_rechazo(self, etnia):
        """Por qué no acepta aliarse con etnia según las reglas (None = no hay motivo)."""
        return etnia.motivo_para_no_aliarse(self.etnia)

    def solicitar_alianza(self, etnia):
        """Propone una alianza a otra etnia. Devuelve si se ha formado."""
        if self.etnia.motivo_para_no_aliarse(etnia):        # las reglas no lo permiten
            return False
        if not etnia.jugador.aceptar_alianza(self.etnia):
            return False
        self.etnia.formar_alianza(etnia)
        return True


class JugadorHumano(Jugador):
    """Juega con el ratón desde la interfaz; el turno acaba al pulsar 'Terminar turno'.
    Puede haber varios en el mismo ordenador: se van pasando el ratón por turnos."""

    def __init__(self, etnia):
        super().__init__(etnia)
        self.turno_terminado = False
        self.preguntar = None        # función de la interfaz que enseña el cuadro Sí/No: preguntar(quien_propone, a_quien)

    def jugar_turno(self):
        terminado = self.turno_terminado
        self.turno_terminado = False
        return terminado

    def aceptar_alianza(self, etnia):
        if self.preguntar is None:
            return False
        return self.preguntar(etnia, self.etnia)


class JugadorBot(Jugador):
    """Un jugador controlado por el ordenador.

    Cada llamada a jugar_turno() hace UNA acción (así la vista puede animarla).
    Orden de prioridades: atacar/mover tropas -> mejorar aldeas -> entrenar tropas.
    """

    pausa = 0.12

    def __init__(self, etnia):
        super().__init__(etnia)
        self.ultimo_turno = -1
        self.preguntadas = []        # a quién ya le propuso alianza (no insiste)

    def jugar_turno(self):
        if self.ultimo_turno != self.juego.turno:        # primera llamada del turno
            self.ultimo_turno = self.juego.turno
            self._diplomacia()
            return False
        hizo_algo = self._mover_tropas() or self._mejorar() or self._entrenar()
        return not hizo_algo

    # ---------- diplomacia ----------
    def aceptar_alianza(self, etnia):
        return self.motivo_rechazo(etnia) is None

    def motivo_rechazo(self, etnia):
        """Por qué rechaza aliarse con etnia (None = acepta).
        Además de las reglas de siempre, nadie quiere aliarse con quien va ganando."""
        motivo = super().motivo_rechazo(etnia)
        if motivo:
            return motivo
        if self._va_ganando(etnia):
            return "vas ganando y te tienen miedo"
        return None

    def _va_ganando(self, etnia):
        rivales = [e.puntuacion() for e in self.juego.etnias_vivas() if e is not etnia]
        return etnia.puntuacion() > max(rivales)

    def _diplomacia(self):
        """Desde la ronda 3, si no tiene aliado, a veces propone una alianza (a cada pueblo una sola vez)."""
        if self.juego.ronda < 3 or self.etnia.aliadas:
            return
        candidatas = [e for e in self.juego.etnias_vivas()
                      if e not in self.preguntadas and self.etnia.motivo_para_no_aliarse(e) is None
                      and not self._va_ganando(e)]
        if candidatas and random.random() < 0.3:
            elegida = random.choice(candidatas)
            self.preguntadas.append(elegida)
            self.solicitar_alianza(elegida)

    # ---------- tropas ----------
    def _mover_tropas(self):
        """Cada tropa: si puede, ataca; si no, avanza (y en la siguiente llamada quizá ataque)."""
        for tropa in list(self.etnia.tropas):
            if tropa.ha_hecho_algo:
                continue
            if self._atacar(tropa):
                return True
            if tropa.puede_moverse() and self._avanzar(tropa):
                return True
            tropa.ha_hecho_algo = True                    # no le queda nada útil: termina
        return False

    def _atacar(self, tropa):
        buenos = [o for o in self.juego.objetivos_de(tropa) if self._compensa(tropa, o)]
        if not buenos:
            return False
        tropa.atacar(min(buenos, key=lambda o: o.vida))   # el más débil primero
        return True

    def _compensa(self, tropa, objetivo):
        """Ataca si lo mata o si sobrevive al contraataque."""
        return tropa.daño_contra(objetivo) >= objetivo.vida or tropa.vida > objetivo.daño_contra(tropa)

    def _avanzar(self, tropa):
        destinos = self.juego.casillas_para_mover(tropa)
        meta = self._elegir_meta(tropa)
        if not destinos or meta is None:
            return False
        pasos = self.juego.tablero.mapa_de_distancias(meta)   # pasos que faltan hasta la meta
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
            if aldea.nivel < NIVEL_MAXIMO and self.etnia.monedas >= aldea.coste_mejora():
                return aldea.mejorar()
        return False

    def _entrenar(self):
        if len(self.etnia.tropas) >= 6 + 4 * len(self.etnia.asentamientos):
            return False
        for aldea in self.etnia.asentamientos:
            if not aldea.casilla.esta_libre():
                continue
            posibles = [tipo for tipo, d in TROPAS.items()
                        if d["nivel"] <= aldea.nivel and d["coste"] <= self.etnia.monedas]
            if posibles:
                elegida = posibles[-1] if random.random() < 0.5 else random.choice(posibles)
                aldea.entrenar_tropa(elegida)
                return True
        return False
