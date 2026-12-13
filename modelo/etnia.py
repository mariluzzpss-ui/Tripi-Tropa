import eventos
from config import MONEDAS_INICIALES, TROPAS, NIVEL_MAXIMO, COSTE_MEJORA, BONO_BOSQUE


class Etnia:
    """Una civilización: tiene monedas, tropas, asentamientos y (como mucho) una aliada."""

    def __init__(self, tipo):
        self.tipo = tipo
        self.monedas = MONEDAS_INICIALES
        self.tropas = []
        self.asentamientos = []
        self.aliadas = []
        self.traidores = []      # quienes le rompieron una alianza: ya no se fía de ellos
        self.jugador = None      # el Jugador que la controla

    def producir_monedas(self):
        ganadas = sum(a.producir_monedas() for a in self.asentamientos)
        self.monedas += ganadas
        eventos.avisar("monedas", etnia=self, cantidad=ganadas)

    def gastar_monedas(self, cantidad):
        """Gasta monedas si hay suficientes. Devuelve si se pudo."""
        if self.monedas < cantidad:
            return False
        self.monedas -= cantidad
        return True

    # ---------- alianzas ----------
    # Reglas: cada pueblo puede tener UN aliado. Los aliados no se atacan ni se quitan
    # aldeas, y si al final solo quedan ellos dos, ganan juntos. Romper una alianza es
    # una traición: el traicionado no vuelve a aliarse nunca con el traidor.

    def es_aliada(self, otra):
        return otra in self.aliadas

    def motivo_para_no_aliarse(self, otra):
        """Por qué esta etnia NO puede aliarse con otra (o None si sí puede)."""
        if otra is self or otra.esta_eliminada():
            return "no es posible"
        if self.es_aliada(otra):
            return "ya sois aliados"
        if self.aliadas:
            return "solo puedes tener un aliado"
        if otra.aliadas:
            return "ya tienen un aliado"
        if self in otra.traidores:
            return "no perdonan tu traición"
        return None

    def formar_alianza(self, otra):
        if otra not in self.aliadas:
            self.aliadas.append(otra)
            otra.aliadas.append(self)
            eventos.avisar("alianza", a=self, b=otra)

    def romper_alianza(self, otra):
        if otra in self.aliadas:
            self.aliadas.remove(otra)
            otra.aliadas.remove(self)
            otra.traidores.append(self)
            eventos.avisar("ruptura", a=self, b=otra)

    # ---------- estado ----------
    def esta_eliminada(self):
        return len(self.asentamientos) == 0

    def desaparecer(self):
        """Se ha quedado sin aldeas: sus tropas se dispersan y su alianza se acaba."""
        for tropa in list(self.tropas):
            tropa.morir()
        for aliada in self.aliadas:
            aliada.aliadas.remove(self)
        self.aliadas.clear()
        eventos.avisar("eliminada", etnia=self)

    def puntuacion(self):
        """3 puntos por cada nivel de aldea + 1 por tropa. Decide quién va ganando."""
        return 3 * sum(a.nivel for a in self.asentamientos) + len(self.tropas)


class Asentamiento:
    """Una aldea. etnia = None significa que es neutral y se puede capturar."""

    def __init__(self, casilla, etnia=None, nivel=1):
        self.casilla = casilla
        self.etnia = etnia
        self.nivel = nivel
        casilla.asentamiento = self
        if etnia:
            etnia.asentamientos.append(self)

    def producir_monedas(self):
        return self.nivel + 1

    def coste_mejora(self):
        return COSTE_MEJORA * self.nivel

    def mejorar(self):
        if self.etnia is None or self.nivel >= NIVEL_MAXIMO:
            return False
        if not self.etnia.gastar_monedas(self.coste_mejora()):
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
        if anterior and anterior.esta_eliminada():   # se ha quedado sin aldeas
            anterior.desaparecer()

    def entrenar_tropa(self, tipo):
        """Crea una tropa en la aldea. Devuelve None si no se puede."""
        datos = TROPAS[tipo]
        if self.etnia is None or not self.casilla.esta_libre() or self.nivel < datos["nivel"]:
            return None
        if not self.etnia.gastar_monedas(datos["coste"]):
            return None
        tropa = Tropa(tipo, self.etnia, self.casilla)
        tropa.ha_hecho_algo = True                   # no puede actuar el turno en que nace
        eventos.avisar("entrenar", tropa=tropa)
        return tropa


class Tropa:
    """Una unidad. Cada turno puede moverse y después atacar (atacar acaba su turno)."""

    def __init__(self, tipo, etnia, casilla):
        datos = TROPAS[tipo]
        self.tipo = tipo
        self.vida = datos["vida"]
        self.vida_max = datos["vida"]
        self.daño = datos["daño"]
        self.defensa = datos["defensa"]
        self.movimiento = datos["movimiento"]
        self.coste = datos["coste"]
        self.ha_movido = False
        self.ha_hecho_algo = False       # True = ya no puede hacer nada más este turno
        self.etnia = etnia
        self.casilla = casilla
        casilla.tropa = self
        etnia.tropas.append(self)

    def puede_moverse(self):
        return not self.ha_movido and not self.ha_hecho_algo

    def defensa_total(self):
        """Defensa base + bono si está en un bosque."""
        bono = BONO_BOSQUE if self.casilla.tipo == "bosque" else 0
        return self.defensa + bono

    def daño_contra(self, objetivo):
        """Vida que le quita a objetivo de un golpe (como mínimo 1)."""
        return max(1, self.daño - objetivo.defensa_total())

    def puede_atacar(self, objetivo):
        pegada = max(abs(self.casilla.x - objetivo.casilla.x), abs(self.casilla.y - objetivo.casilla.y)) == 1
        enemiga = objetivo.etnia is not self.etnia and not self.etnia.es_aliada(objetivo.etnia)
        return not self.ha_hecho_algo and pegada and enemiga

    def atacar(self, objetivo):
        golpe = self.daño_contra(objetivo)
        eventos.avisar("ataque", atacante=self, objetivo=objetivo, daño=golpe)
        objetivo.recibir_daño(golpe)
        self.ha_hecho_algo = True
        if objetivo.vida > 0:                       # si sobrevive, contraataca
            respuesta = objetivo.daño_contra(self)
            eventos.avisar("ataque", atacante=objetivo, objetivo=self, daño=respuesta)
            self.recibir_daño(respuesta)

    def moverse(self, casilla):
        origen = self.casilla
        origen.tropa = None
        casilla.tropa = self
        self.casilla = casilla
        self.ha_movido = True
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
        self.ha_movido = False
        self.ha_hecho_algo = False
        aldea = self.casilla.asentamiento       # descansar en casa cura
        if aldea and aldea.etnia is self.etnia and self.vida < self.vida_max:
            cura = min(3, self.vida_max - self.vida)
            self.vida += cura
            eventos.avisar("cura", tropa=self, cantidad=cura)
