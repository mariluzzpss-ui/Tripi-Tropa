"""Interfaz de la partida: barra superior, marcador de pueblos, minimapa, panel de información,
panel de la aldea (entrenar / mejorar), consejo, botón de turno, avisos y cartel de turno.

La interfaz se ve desde el pueblo de quien juega ahora (partida.yo). Con varios jugadores en el
mismo ordenador eso va cambiando de un turno a otro."""
import math

import pygame

from config import ANCHO, ALTO, TROPAS, NIVEL_MAXIMO, BONO_BOSQUE
from vista import recursos as R
from vista.recursos import escribir, CUERPO, PEQUENA, ETIQUETA, NUMERO, TITULO

TERRENO = {"llanura": "LLANURA", "bosque": "BOSQUE", "montaña": "MONTAÑA", "agua": "MAR"}
AYUDA = ["Clic en tu tropa: se mueve a lo blanco,",
         "y después puede atacar a lo rojo",
         "Clic en tu aldea para entrenar tropas",
         "Arrastra el mapa (o flechas) para moverte",
         "Pisa aldeas ajenas para capturarlas",
         "ALIAR: no os atacáis y podéis ganar juntos"]


class Hud:
    def __init__(self, partida):
        self.p = partida
        self.avisos = []           # [texto, color, tiempo que le queda]
        self.cinta = None          # [texto, color, tiempo] cartel grande en el centro
        self.botones = []
        self.zonas = []            # rectángulos de la interfaz (para no pinchar el mapa por detrás)
        self.tipo_señalado = None  # tipo de tropa bajo el ratón en el panel de la aldea
        self.rect_minimapa = pygame.Rect(0, 0, 0, 0)

    # ---------- avisos ----------
    def aviso(self, mensaje, color=R.CREMA):
        self.avisos.append([mensaje, color, 3.5])
        del self.avisos[:-3]                      # como mucho 3 a la vez

    def poner_cinta(self, mensaje, color):
        self.cinta = [mensaje, color, 1.3]

    def actualizar(self, dt):
        for a in self.avisos:
            a[2] -= dt
        self.avisos = [a for a in self.avisos if a[2] > 0]
        if self.cinta:
            self.cinta[2] -= dt
            if self.cinta[2] <= 0:
                self.cinta = None

    def reaccionar(self, tipo, d):
        """Mensajes de lo que pasa. Si juega una sola persona le hablan de 'tú';
        con varias, se dice siempre el nombre de cada pueblo."""
        yo = self.p.unico
        if tipo == "alianza":
            if yo in (d["a"], d["b"]):
                otra = d["b"] if d["a"] is yo else d["a"]
                self.aviso(f"¡Ahora eres aliado de los {otra.tipo}!", R.VERDE)
            else:
                self.aviso(f"Los {d['a'].tipo} y los {d['b'].tipo} se alían", R.CREMA)
        elif tipo == "ruptura":
            if d["b"] is yo:
                self.aviso(f"¡Los {d['a'].tipo} te han traicionado!", R.ROJO)
            elif d["a"] is yo:
                self.aviso(f"Has roto la alianza con los {d['b'].tipo}", R.ROJO)
            else:
                self.aviso(f"Los {d['a'].tipo} traicionan a los {d['b'].tipo}", R.CREMA)
        elif tipo == "captura":
            nueva, antes = d["asentamiento"].etnia, d["anterior"]
            if antes is yo:
                self.aviso(f"¡Los {nueva.tipo} te arrebatan una aldea!", R.ROJO)
            elif nueva is yo:
                self.aviso("¡Has capturado una aldea!", R.ORO_TEXTO)
            else:
                self.aviso(f"Los {nueva.tipo} capturan una aldea", R.CREMA)
        elif tipo == "eliminada":
            self.aviso(f"¡Los {d['etnia'].tipo} han caído!", R.ROJO)
        elif tipo == "monedas" and self.p.es_humano(d["etnia"]) and d["cantidad"] > 0:
            self.aviso(f"+{d['cantidad']} monedas" + ("" if yo else f" para los {d['etnia'].tipo}"), R.ORO_TEXTO)

    # ---------- dibujo ----------
    def dibujar(self, sup, raton):
        self.botones, self.zonas = [], []
        p = self.p
        actual = p.juego.get_jugador_actual()
        turno_humano = p.es_turno_humano()
        self._barra_superior(sup, actual, turno_humano)
        self._marcador(sup, turno_humano)
        self._minimapa(sup)
        if turno_humano:
            self._panel_aldea(sup, raton)
            self._consejo(sup)
        self._info(sup)
        self._boton_turno(sup, turno_humano)
        self._avisos(sup)
        for b in self.botones:
            b.dibujar(sup, raton)
        self._cinta(sup)

    def clic(self, pos):
        for b in self.botones:
            if b.contiene(pos):
                R.reproducir("clic")
                b.pulsar()
                return True
        if self.rect_minimapa.collidepoint(pos):          # clic en el minimapa: la cámara salta ahí
            x, y = self.p.mundo.minimapa.a_mundo(pos[0] - self.rect_minimapa.x, pos[1] - self.rect_minimapa.y)
            self.p.mundo.camara.mirar(x, y)
            return True
        return any(z.collidepoint(pos) for z in self.zonas)

    def _barra_superior(self, sup, actual, turno_humano):
        R.panel(sup, (-14, -14, ANCHO + 28, 60), corte=14)
        yo, juego = self.p.yo, self.p.juego
        ronda = escribir(sup, f"RONDA {min(juego.ronda, juego.max_rondas)} / {juego.max_rondas}", 22, 9, R.CREMA, ETIQUETA)
        self._reloj(sup, ronda.right + 22, 22)
        if turno_humano and self.p.unico:
            nombre = "¡Tu turno!"
        elif turno_humano:
            nombre = f"Jugador {self.p.numero(actual.etnia)}: turno de los {actual.etnia.tipo}"
        else:
            nombre = f"Turno de los {actual.etnia.tipo}" + "." * (1 + int(self.p.mundo.tiempo * 3) % 3)
        x = ANCHO // 2 - (R.ancho(nombre, ETIQUETA) + 30) // 2
        R.dibujar(sup, R.nombre_emblema(actual.etnia.tipo), x + 11, 22)
        escribir(sup, nombre, x + 30, 9, R.aclarar(R.COLOR_ETNIA[actual.etnia.tipo], 0.25), ETIQUETA)
        produccion = sum(a.producir_monedas() for a in yo.asentamientos)
        nota = escribir(sup, f"+{produccion} por turno", ANCHO - 22, 14, R.GRIS, PEQUENA, "der")
        numero = escribir(sup, str(yo.monedas), nota.x - 12, 6, R.ORO_TEXTO, NUMERO, "der")
        R.dibujar(sup, "iconos/moneda", numero.x - 16, 22)
        R.dibujar(sup, R.nombre_emblema(yo.tipo), numero.x - 44, 22)          # de quién son estas monedas
        if not turno_humano and not self.p.fin:
            escribir(sup, "Mantén ESPACIO para acelerar", ANCHO // 2, 50, R.GRIS, PEQUENA, "centro")

    def _reloj(self, sup, x, y):
        """Sol o luna según la hora del día, y su nombre (AMANECER, DÍA, ATARDECER, NOCHE)."""
        cielo = self.p.mundo.cielo
        if cielo.noche() > 0.5:                                  # luna creciente
            pygame.draw.circle(sup, R.CREMA, (x, y), 9)
            pygame.draw.circle(sup, R.PANEL, (x + 5, y - 3), 8)
        else:                                                    # sol con rayos
            for k in range(8):
                a = k * math.pi / 4 + self.p.mundo.tiempo * 0.5
                pygame.draw.line(sup, R.ORO_TEXTO, (x + math.cos(a) * 9, y + math.sin(a) * 9),
                                 (x + math.cos(a) * 13, y + math.sin(a) * 13), 2)
            pygame.draw.circle(sup, R.ORO_TEXTO, (x, y), 7)
        escribir(sup, cielo.nombre(), x + 20, y - 9, R.GRIS, PEQUENA)

    def _minimapa(self, sup):
        mini = self.p.mundo.minimapa
        w, h = mini.tamaño()
        caja = pygame.Rect(ANCHO - w - 32, 54, w + 20, h + 20)
        R.panel(sup, caja)
        self.zonas.append(caja)
        self.rect_minimapa = pygame.Rect(caja.x + 10, caja.y + 10, w, h)
        mini.dibujar(sup, caja.x + 10, caja.y + 10, self.p.juego, self.p.mundo.camara)

    def _marcador(self, sup, turno_humano):
        """Una fila por pueblo: aldeas, tropas, puntos y la diplomacia."""
        juego, yo = self.p.juego, self.p.yo
        caja = pygame.Rect(12, 54, 352, 14 + 32 * len(juego.jugadores))
        R.panel(sup, caja)
        self.zonas.append(caja)
        actual = juego.get_jugador_actual().etnia
        for i, jugador in enumerate(juego.jugadores):
            e = jugador.etnia
            y = caja.y + 7 + i * 32
            if yo.es_aliada(e):                                   # tu aliado, en verde
                pygame.draw.rect(sup, R.mezclar(R.PANEL, R.VERDE, 0.25), (caja.x + 5, y, caja.w - 10, 30), border_radius=6)
            elif e is actual:
                pygame.draw.rect(sup, R.PANEL_CLARO, (caja.x + 5, y, caja.w - 10, 30), border_radius=6)
            R.dibujar(sup, R.nombre_emblema(e.tipo), caja.x + 20, y + 15)
            color = R.GRIS if e.esta_eliminada() else R.aclarar(R.COLOR_ETNIA[e.tipo], 0.25)
            escribir(sup, e.tipo, caja.x + 36, y + 3, color, CUERPO)
            if e.esta_eliminada():
                escribir(sup, "CAÍDOS", caja.right - 12, y + 4, R.GRIS, ETIQUETA, "der")
                continue
            R.dibujar(sup, "iconos/casa", caja.x + 134, y + 19)
            escribir(sup, str(len(e.asentamientos)), caja.x + 147, y + 3, R.CREMA, ETIQUETA)
            R.dibujar(sup, "iconos/espada", caja.x + 174, y + 15)
            escribir(sup, str(len(e.tropas)), caja.x + 187, y + 3, R.CREMA, ETIQUETA)
            puntos = escribir(sup, str(e.puntuacion()), caja.x + 212, y + 3, R.ORO_TEXTO, ETIQUETA)
            escribir(sup, "pts", puntos.right + 2, y + 7, R.ORO_TEXTO, PEQUENA)
            self._diplomacia(sup, e, caja.right - 74, y + 3, turno_humano)

    def _diplomacia(self, sup, e, x, y, turno_humano):
        """Columna derecha del marcador: tú, tu aliado (ROMPER) y con quién va aliado cada uno."""
        yo = self.p.yo
        if e is yo and self.p.es_humano(e):
            escribir(sup, "TÚ", x + 62, y + 1, R.ORO_TEXTO, ETIQUETA, "der")
        elif not self.p.humanos:                                  # solo bots: aquí no hay diplomacia que hacer
            if e.aliadas:
                escribir(sup, "con", x + 6, y + 2, R.GRIS, PEQUENA)
                R.dibujar(sup, R.nombre_emblema(e.aliadas[0].tipo), x + 46, y + 12)
        elif yo.es_aliada(e):
            self.botones.append(R.Boton((x, y, 64, 24), "ROMPER", lambda: self.p.romper_alianza(e),
                                         R.BOTON_ROJO, turno_humano, fuente=PEQUENA))
        elif e.aliadas:                                           # aliado de otro pueblo
            escribir(sup, "con", x + 6, y + 2, R.GRIS, PEQUENA)
            R.dibujar(sup, R.nombre_emblema(e.aliadas[0].tipo), x + 46, y + 12)
        else:
            self.botones.append(R.Boton((x, y, 64, 24), "ALIAR", lambda: self.p.proponer_alianza(e),
                                         R.BOTON_VERDE, turno_humano, fuente=PEQUENA))

    def _stats(self, sup, x, y, vida, daño, defensa, movimiento):
        for icono, valor in (("corazon", vida), ("espada", daño), ("escudo", defensa), ("mover", movimiento)):
            R.dibujar(sup, "iconos/" + icono, x + 11, y + 13)
            r = escribir(sup, str(valor), x + 26, y, R.CREMA, ETIQUETA)
            x = r.right + 18

    def _info(self, sup):
        """Panel de abajo a la izquierda. Enseña, por orden de prioridad: la tropa que vas a
        entrenar, el resultado del ataque que vas a hacer, la casilla elegida o la ayuda
        (la ayuda solo en las primeras rondas). Su alto se ajusta a lo que tiene dentro."""
        p = self.p
        atacante = p.sel.tropa if p.sel and p.sel.tropa and p.sel.tropa.etnia is p.yo else None
        objetivo = p.cursor.tropa if p.cursor else None
        c = p.sel or p.cursor
        if self.tipo_señalado:
            alto, dibujar = 136, lambda x, y: self._info_entrenar(sup, x, y)
        elif atacante and objetivo in p.juego.objetivos_de(atacante):
            alto, dibujar = 136, lambda x, y: self._info_ataque(sup, x, y, atacante, objetivo)
        elif c:
            alto = 56 + (66 if c.tropa else 0) + (52 if c.asentamiento else 0) + (0 if c.tropa or c.asentamiento else 30)
            dibujar = lambda x, y: self._info_casilla(sup, x, y, caja, c)
        elif p.juego.ronda <= 2:
            alto, dibujar = 46 + 27 * len(AYUDA), lambda x, y: self._ayuda(sup, x, y)
        else:
            return
        caja = pygame.Rect(12, ALTO - 12 - alto, 392, alto)
        R.panel(sup, caja)
        self.zonas.append(caja)
        dibujar(caja.x + 20, caja.y + 14)

    def _ayuda(self, sup, x, y):
        escribir(sup, "CÓMO SE JUEGA", x, y, R.ORO_TEXTO, ETIQUETA)
        for i, linea in enumerate(AYUDA):
            escribir(sup, linea, x, y + 30 + i * 27, R.CREMA, CUERPO)

    def _info_entrenar(self, sup, x, y):
        d = TROPAS[self.tipo_señalado]
        escribir(sup, self.tipo_señalado.upper(), x, y, R.ORO_TEXTO, ETIQUETA)
        self._stats(sup, x, y + 34, d["vida"], d["daño"], d["defensa"], d["movimiento"])
        escribir(sup, f"Cuesta {d['coste']} monedas · Aldea de nivel {d['nivel']}", x, y + 72, R.CREMA, CUERPO)
        escribir(sup, "Nace sin poder actuar hasta el turno siguiente", x, y + 100, R.GRIS, PEQUENA)

    def _info_ataque(self, sup, x, y, atacante, objetivo):
        """Lo que va a pasar si atacas: así el combate se entiende antes de hacerlo."""
        escribir(sup, f"ATACAR A {objetivo.tipo.upper()} ({objetivo.etnia.tipo})", x, y, R.ROJO, ETIQUETA)
        golpe = atacante.daño_contra(objetivo)
        if golpe >= objetivo.vida:
            escribir(sup, f"Le quitas {golpe} de vida: ¡lo derrotas!", x, y + 36, R.VERDE, CUERPO)
            escribir(sup, "No podrá devolverte el golpe", x, y + 64, R.GRIS, CUERPO)
            return
        respuesta = objetivo.daño_contra(atacante)
        escribir(sup, f"Le quitas {golpe} de vida ({objetivo.vida} → {objetivo.vida - golpe})", x, y + 36, R.CREMA, CUERPO)
        color = R.ROJO if respuesta >= atacante.vida else R.CREMA
        final = "¡tu tropa caería!" if respuesta >= atacante.vida else f"({atacante.vida} → {atacante.vida - respuesta})"
        escribir(sup, f"Te devuelve {respuesta} de vida {final}", x, y + 64, color, CUERPO)
        escribir(sup, "Daño = ataque − defensa (mínimo 1)", x, y + 104, R.GRIS, PEQUENA)

    def _info_casilla(self, sup, x, y, caja, c):
        titulo = TERRENO[c.tipo] + (f"   +{BONO_BOSQUE} DEFENSA" if c.tipo == "bosque" else "")
        escribir(sup, titulo, x, y, R.ORO_TEXTO, ETIQUETA)
        y += 32
        yo = self.p.yo
        if c.tropa:
            t = c.tropa
            r = escribir(sup, t.tipo, x, y, R.aclarar(R.COLOR_ETNIA[t.etnia.tipo], 0.25), CUERPO)
            escribir(sup, t.etnia.tipo, r.right + 10, y, R.GRIS, CUERPO)
            if t.etnia is yo:
                if not self.p.juego.puede_actuar(t):
                    estado, color = "Ya no puede hacer nada", R.GRIS
                elif t.ha_movido:
                    estado, color = "Aún puede atacar", R.VERDE
                else:
                    estado, color = "Lista para actuar", R.VERDE
            else:
                estado, color = ("Aliada", R.VERDE) if yo.es_aliada(t.etnia) else ("Enemiga", R.ROJO)
            escribir(sup, estado, caja.right - 20, y, color, CUERPO, "der")
            self._stats(sup, x, y + 30, f"{t.vida}/{t.vida_max}", t.daño, t.defensa_total(), t.movimiento)
            y += 66
        if c.asentamiento:
            a = c.asentamiento
            dueno = a.etnia.tipo if a.etnia else "nadie"
            color = R.aclarar(R.COLOR_ETNIA[dueno], 0.25) if a.etnia else R.CREMA
            escribir(sup, f"Aldea de nivel {a.nivel} · de {dueno}", x, y, color, CUERPO)
            if a.etnia is None:
                nota = "Písala con una tropa para capturarla"
            elif a.etnia is yo or yo.es_aliada(a.etnia):
                nota = f"Produce {a.producir_monedas()} monedas por turno"
            else:
                nota = "Písala con una tropa para quitársela"
            escribir(sup, nota, x, y + 26, R.GRIS, PEQUENA)
        elif not c.tropa:
            escribir(sup, "Casilla libre" if c.esta_libre() else "No se puede pisar", x, y, R.GRIS, CUERPO)

    def _panel_aldea(self, sup, raton):
        self.tipo_señalado = None
        c = self.p.sel
        if not c or not c.asentamiento or c.asentamiento.etnia is not self.p.yo:
            return
        aldea, etnia = c.asentamiento, self.p.yo
        ocupada = not c.esta_libre()
        alto = 236 + (26 if ocupada else 0)
        caja = pygame.Rect(ANCHO - 324, ALTO - 12 - alto, 312, alto)
        R.panel(sup, caja)
        self.zonas.append(caja)
        escribir(sup, f"ALDEA · NIVEL {aldea.nivel}", caja.x + 18, caja.y + 14, R.ORO_TEXTO, ETIQUETA)
        escribir(sup, f"+{aldea.producir_monedas()} monedas/turno", caja.right - 18, caja.y + 17, R.GRIS, PEQUENA, "der")
        y = caja.y + 48
        if ocupada:
            escribir(sup, "Mueve la tropa de encima para entrenar", caja.x + 18, y - 4, R.ROJO, PEQUENA)
            y += 26
        for tipo, datos in TROPAS.items():
            bloqueada = aldea.nivel < datos["nivel"]
            puede = not ocupada and not bloqueada and etnia.monedas >= datos["coste"]
            boton = R.Boton((caja.x + 12, y, caja.w - 24, 34), tipo, lambda t=tipo: self.p.entrenar(t), R.BOTON, puede,
                             precio=datos["coste"], nota=f"NIVEL {datos['nivel']}" if bloqueada else None)
            if boton.contiene(raton):
                self.tipo_señalado = tipo
            self.botones.append(boton)
            y += 38
        maximo = aldea.nivel >= NIVEL_MAXIMO
        self.botones.append(R.Boton((caja.x + 12, y + 4, caja.w - 24, 34), "Mejorar aldea", self.p.mejorar, R.BOTON_ORO,
                                     not maximo and etnia.monedas >= aldea.coste_mejora(),
                                     precio=None if maximo else aldea.coste_mejora(), nota="MÁXIMO" if maximo else None))

    def _consejo(self, sup):
        """Una frase encima del botón de turno que dice qué te queda por hacer."""
        juego, yo = self.p.juego, self.p.yo
        por_usar = [t for t in yo.tropas if juego.puede_actuar(t)]
        barata = min(d["coste"] for d in TROPAS.values())
        aldeas_libres = [a for a in yo.asentamientos if a.casilla.esta_libre()]
        if len(por_usar) == 1:
            mensaje = "Te queda 1 tropa por usar"
        elif por_usar:
            mensaje = f"Te quedan {len(por_usar)} tropas por usar"
        elif aldeas_libres and yo.monedas >= barata:
            mensaje = "Puedes entrenar tropas: haz clic en tu aldea"
        else:
            mensaje = "Ya no te queda nada: termina el turno"
        escribir(sup, mensaje, ANCHO // 2, ALTO - 100, R.CREMA, CUERPO, "centro")

    def _boton_turno(self, sup, turno_humano):
        juego, yo = self.p.juego, self.p.yo
        color = R.BOTON_VERDE
        if turno_humano and not any(juego.puede_actuar(t) for t in yo.tropas):   # ya no queda nada: llama la atención
            color = R.mezclar(R.BOTON_VERDE, R.ORO, 0.3 + 0.3 * math.sin(self.p.mundo.tiempo * 6))
        self.botones.append(R.Boton((ANCHO // 2 - 130, ALTO - 70, 260, 54), "TERMINAR TURNO", self.p.terminar_turno,
                                     color, turno_humano, fuente=R.BOTON_GRANDE))

    def _avisos(self, sup):
        for i, (mensaje, color, resto) in enumerate(self.avisos):
            imagen = R.render(mensaje, PEQUENA, color)
            w = imagen.get_width() + 32
            caja = pygame.Rect(ANCHO // 2 - w // 2, 66 + i * 34, w, 30)
            R.panel(sup, caja, corte=7)
            sup.blit(imagen, (caja.x + 16, caja.y + 5))

    def _cinta(self, sup):
        """Cartel grande en el centro (por ejemplo "¡TU TURNO!") que dura un momento."""
        if not self.cinta:
            return
        mensaje, color, resto = self.cinta
        imagen = R.render(mensaje, TITULO, color)
        w = imagen.get_width() + 140
        x = ANCHO // 2 - w // 2
        R.panel(sup, (x, ALTO // 2 - 60, w, 96), corte=18)
        pygame.draw.rect(sup, color, (x + 40, ALTO // 2 - 48, w - 80, 6))
        sup.blit(imagen, (x + 70, ALTO // 2 - 36))
