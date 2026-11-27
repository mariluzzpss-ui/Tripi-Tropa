import eventos
from config import TROPAS, BONO_BOSQUE


class Tropa:
    """Una unidad. Cada turno puede hacer UNA cosa: moverse o atacar."""

    def __init__(self, tipo, etnia, casilla):
        datos = TROPAS[tipo]
        self.tipo = tipo
        self.vida = datos["vida"]
        self.vida_max = datos["vida"]
        self.daño = datos["daño"]
        self.defensa = datos["defensa"]
        self.movimiento = datos["movimiento"]
        self.coste = datos["coste"]
        self.ha_hecho_algo = False
        self.etnia = etnia
        self.casilla = casilla
        casilla.tropa = self
        etnia.tropas.append(self)

    def defensa_total(self):
        """Defensa base + bono si está en un bosque."""
        bono = BONO_BOSQUE if self.casilla.tipo == "bosque" else 0
        return self.defensa + bono

    def puede_atacar(self, objetivo):
        pegada = max(abs(self.casilla.x - objetivo.casilla.x), abs(self.casilla.y - objetivo.casilla.y)) == 1
        enemiga = objetivo.etnia is not self.etnia and not self.etnia.es_aliada(objetivo.etnia)
        return not self.ha_hecho_algo and pegada and enemiga

    def atacar(self, objetivo):
        golpe = max(1, self.daño - objetivo.defensa_total())
        eventos.avisar("ataque", atacante=self, objetivo=objetivo, daño=golpe)
        objetivo.recibir_daño(golpe)
        self.ha_hecho_algo = True
        if objetivo.vida > 0:                       # si sobrevive, contraataca
            respuesta = max(1, objetivo.daño - self.defensa_total())
            eventos.avisar("ataque", atacante=objetivo, objetivo=self, daño=respuesta)
            self.recibir_daño(respuesta)

    def moverse(self, casilla):
        origen = self.casilla
        origen.tropa = None
        casilla.tropa = self
        self.casilla = casilla
        self.ha_hecho_algo = True
        eventos.avisar("mover", tropa=self, origen=origen, destino=casilla)
        aldea = casilla.asentamiento             # ¿pisa una aldea que no es suya?
        if aldea and aldea.etnia is not self.etnia and not self.etnia.es_aliada(aldea.etnia):
            aldea.capturar(self.etnia)

    def recibir_daño(self, cantidad):
        self.vida -= cantidad
        if self.vida <= 0:
            self.morir()

    def morir(self):
        self.casilla.tropa = None
        self.etnia.tropas.remove(self)
        eventos.avisar("muerte", tropa=self, casilla=self.casilla)

    def reiniciar_turno(self):
        self.ha_hecho_algo = False
        aldea = self.casilla.asentamiento       # descansar en casa cura
        if aldea and aldea.etnia is self.etnia and self.vida < self.vida_max:
            cura = min(3, self.vida_max - self.vida)
            self.vida += cura
            eventos.avisar("cura", tropa=self, cantidad=cura)
