"""Interfaz de la partida: barra superior, marcador de pueblos, panel de información,
panel de la aldea (entrenar / mejorar), botón de turno, avisos y cartel de turno."""
import math

import pygame

from config import ANCHO, ALTO, MAX_RONDAS, TROPAS, NIVEL_MAXIMO, BONO_BOSQUE
from vista import paleta as P
from vista import sprites, texto, ui
from vista.texto import escribir, CUERPO, PEQUENA, ETIQUETA, NUMERO, TITULO

TERRENO = {"llanura": "LLANURA", "bosque": "BOSQUE", "montaña": "MONTAÑA", "agua": "MAR"}


class Hud:
    def __init__(self, partida):
        self.p = partida
        self.avisos = []         # [texto, color, tiempo que le queda]
        self.cinta = None        # [texto, color, tiempo] cartel grande en el centro
        self.botones = []
        self.zonas = []          # rectángulos de la interfaz (para no pinchar el mapa por detrás)
        self.tipo_señalado = None  # tipo de tropa bajo el ratón en el panel de la aldea

    # ---------- avisos ----------
    def aviso(self, mensaje, color=P.CREMA):
        self.avisos.append([mensaje, color, 4.0])
        del self.avisos[:-4]

    def poner_cinta(self, mensaje, color):
        self.cinta = [mensaje, color, 1.6]

    def actualizar(self, dt):
        for a in self.avisos:
            a[2] -= dt
        self.avisos = [a for a in self.avisos if a[2] > 0]
        if self.cinta:
            self.cinta[2] -= dt
            if self.cinta[2] <= 0:
                self.cinta = None

    def reaccionar(self, tipo, d):
        yo = self.p.humano.etnia
        if tipo == "alianza":
            color = P.VERDE if yo in (d["a"], d["b"]) else P.CREMA
            self.aviso(f"Los {d['a'].tipo} y los {d['b'].tipo} se alían", color)
        elif tipo == "ruptura":
            color = P.ROJO if yo in (d["a"], d["b"]) else P.CREMA
            self.aviso(f"Los {d['a'].tipo} rompen su alianza con los {d['b'].tipo}", color)
        elif tipo == "captura":
            nueva, antes = d["asentamiento"].etnia, d["anterior"]
            if antes is yo:
                self.aviso(f"¡Los {nueva.tipo} te arrebatan una aldea!", P.ROJO)
            elif nueva is yo:
                self.aviso("¡Has capturado una aldea!", P.ORO_TEXTO)
            else:
                self.aviso(f"Los {nueva.tipo} capturan una aldea", P.CREMA)
        elif tipo == "eliminada":
            self.aviso(f"¡Los {d['etnia'].tipo} han caído!", P.ROJO)
        elif tipo == "solo_uno":
            self.aviso("¡Solo puede quedar uno! Se rompen las alianzas", P.ORO_TEXTO)
        elif tipo == "trufas" and d["etnia"] is yo and d["cantidad"] > 0:
            self.aviso(f"+{d['cantidad']} trufas", P.ORO_TEXTO)

    # ---------- dibujo ----------
    def dibujar(self, sup, raton):
        self.botones, self.zonas = [], []
        p = self.p
        actual = p.juego.get_jugador_actual()
        turno_humano = actual is p.humano and not p.fin
        self._barra_superior(sup, actual, turno_humano)
        self._marcador(sup, turno_humano)
        if turno_humano:
            self._panel_aldea(sup, raton)
        self._info(sup, p.sel or p.cursor)
        self._boton_turno(sup, turno_humano)
        self._avisos(sup)
        for b in self.botones:
            b.dibujar(sup, raton)
        self._cinta(sup)

    def clic(self, pos):
        for b in self.botones:
            if b.contiene(pos):
                b.pulsar()
                return True
        return any(z.collidepoint(pos) for z in self.zonas)

    def _barra_superior(self, sup, actual, turno_humano):
        ui.panel(sup, (-14, -14, ANCHO + 28, 60), corte=14)
        yo = self.p.humano.etnia
        escribir(sup, f"RONDA {min(self.p.juego.ronda, MAX_RONDAS)} / {MAX_RONDAS}", 22, 9, P.CREMA, ETIQUETA)
        puntos = "" if turno_humano else "." * (1 + int(self.p.mundo.tiempo * 3) % 3)
        nombre = f"Turno de los {actual.etnia.tipo}{puntos}"
        x = ANCHO // 2 - (texto.ancho(nombre, ETIQUETA) + 30) // 2
        sprites.dibujar(sup, sprites.nombre_emblema(actual.etnia.tipo), x + 11, 22)
        escribir(sup, nombre, x + 30, 9, P.aclarar(P.COLOR_ETNIA[actual.etnia.tipo], 0.25), ETIQUETA)
        produccion = sum(a.producir_trufas() for a in yo.asentamientos)
        nota = escribir(sup, f"+{produccion} por turno", ANCHO - 22, 14, P.GRIS, PEQUENA, "der")
        numero = escribir(sup, str(yo.trufas), nota.x - 12, 6, P.ORO_TEXTO, NUMERO, "der")
        sprites.dibujar(sup, "iconos/trufa", numero.x - 16, 22)
        if not turno_humano and not self.p.fin:
            escribir(sup, "Mantén ESPACIO para acelerar", ANCHO // 2, 50, P.GRIS, PEQUENA, "centro")

    def _marcador(self, sup, turno_humano):
        juego, yo = self.p.juego, self.p.humano.etnia
        caja = pygame.Rect(12, 56, 318, 20 + 38 * len(juego.jugadores))
        ui.panel(sup, caja)
        self.zonas.append(caja)
        actual = juego.get_jugador_actual().etnia
        for i, jugador in enumerate(juego.jugadores):
            e = jugador.etnia
            y = caja.y + 10 + i * 38
            if e is actual:
                pygame.draw.rect(sup, P.PANEL_CLARO, (caja.x + 6, y, caja.w - 12, 36), border_radius=6)
            caida = e.esta_eliminada()
            sprites.dibujar(sup, sprites.nombre_emblema(e.tipo), caja.x + 26, y + 18)
            color = P.GRIS if caida else P.aclarar(P.COLOR_ETNIA[e.tipo], 0.25)
            escribir(sup, e.tipo, caja.x + 46, y + 6, color, CUERPO)
            if caida:
                escribir(sup, "CAÍDOS", caja.right - 16, y + 7, P.GRIS, ETIQUETA, "der")
                continue
            sprites.dibujar(sup, "iconos/casa", caja.x + 140, y + 22)
            escribir(sup, str(len(e.asentamientos)), caja.x + 154, y + 6, P.CREMA, ETIQUETA)
            sprites.dibujar(sup, "iconos/espada", caja.x + 190, y + 18)
            escribir(sup, str(len(e.tropas)), caja.x + 204, y + 6, P.CREMA, ETIQUETA)
            boton = (caja.right - 82, y + 5, 72, 26)
            if e is yo:
                escribir(sup, "TÚ", caja.right - 24, y + 7, P.ORO_TEXTO, ETIQUETA, "der")
            elif yo.es_aliada(e):
                self.botones.append(ui.Boton(boton, "ROMPER", lambda e=e: self.p.romper_alianza(e), P.BOTON_ROJO, turno_humano,
                                             fuente=PEQUENA))
            else:
                self.botones.append(ui.Boton(boton, "ALIAR", lambda e=e: self.p.proponer_alianza(e), P.BOTON_VERDE, turno_humano,
                                             fuente=PEQUENA))

    def _stats(self, sup, x, y, vida, daño, defensa, movimiento):
        for icono, valor in (("corazon", vida), ("espada", daño), ("escudo", defensa), ("mover", movimiento)):
            sprites.dibujar(sup, "iconos/" + icono, x + 11, y + 13)
            r = escribir(sup, str(valor), x + 26, y, P.CREMA, ETIQUETA)
            x = r.right + 18

    def _info(self, sup, c):
        caja = pygame.Rect(12, ALTO - 200, 392, 188)
        ui.panel(sup, caja)
        self.zonas.append(caja)
        x, y = caja.x + 20, caja.y + 16
        if self.tipo_señalado:                                # ficha de la tropa que se va a entrenar
            d = TROPAS[self.tipo_señalado]
            escribir(sup, self.tipo_señalado.upper(), x, y, P.ORO_TEXTO, ETIQUETA)
            self._stats(sup, x, y + 34, d["vida"], d["daño"], d["defensa"], d["movimiento"])
            escribir(sup, f"Cuesta {d['coste']} trufas · Aldea de nivel {d['nivel']}", x, y + 72, P.CREMA, CUERPO)
            escribir(sup, "Nace sin poder actuar hasta el turno siguiente", x, y + 100, P.GRIS, PEQUENA)
            return
        if c is None:
            escribir(sup, "CÓMO SE JUEGA", x, y, P.ORO_TEXTO, ETIQUETA)
            for i, linea in enumerate(["Clic en tu tropa para elegirla", "Casillas blancas: moverse · rojas: atacar",
                                       "Clic en tu aldea para entrenar tropas", "Clic derecho: cancelar"]):
                escribir(sup, linea, x, y + 32 + i * 30, P.CREMA, CUERPO)
            return
        titulo = TERRENO[c.tipo] + (f"   +{BONO_BOSQUE} DEFENSA" if c.tipo == "bosque" else "")
        escribir(sup, titulo, x, y, P.ORO_TEXTO, ETIQUETA)
        y += 32
        if c.tropa:
            t = c.tropa
            r = escribir(sup, t.tipo, x, y, P.aclarar(P.COLOR_ETNIA[t.etnia.tipo], 0.25), CUERPO)
            escribir(sup, t.etnia.tipo, r.right + 10, y, P.GRIS, CUERPO)
            yo = self.p.humano.etnia
            if t.etnia is yo:
                estado, color = ("Ya ha actuado", P.GRIS) if t.ha_hecho_algo else ("Lista para actuar", P.VERDE)
            else:
                estado, color = ("Aliada", P.VERDE) if yo.es_aliada(t.etnia) else ("Enemiga", P.ROJO)
            escribir(sup, estado, caja.right - 20, y, color, CUERPO, "der")
            self._stats(sup, x, y + 30, f"{t.vida}/{t.vida_max}", t.daño, t.defensa_total(), t.movimiento)
            y += 66
        if c.asentamiento:
            a = c.asentamiento
            dueno = a.etnia.tipo if a.etnia else "nadie"
            color = P.aclarar(P.COLOR_ETNIA[dueno], 0.25) if a.etnia else P.CREMA
            escribir(sup, f"Aldea de nivel {a.nivel} · de {dueno}", x, y, color, CUERPO)
            nota = f"Produce {a.producir_trufas()} trufas por turno" if a.etnia else "Písala con una tropa para capturarla"
            escribir(sup, nota, x, y + 26, P.GRIS, PEQUENA)
        elif not c.tropa and c.tipo != "agua":
            escribir(sup, "Casilla libre" if c.esta_libre() else "No se puede pisar", x, y, P.GRIS, CUERPO)

    def _panel_aldea(self, sup, raton):
        self.tipo_señalado = None
        c = self.p.sel
        if not c or not c.asentamiento or c.asentamiento.etnia is not self.p.humano.etnia:
            return
        aldea, etnia = c.asentamiento, self.p.humano.etnia
        caja = pygame.Rect(ANCHO - 324, ALTO - 248, 312, 236)
        ui.panel(sup, caja)
        self.zonas.append(caja)
        escribir(sup, f"ALDEA · NIVEL {aldea.nivel}", caja.x + 18, caja.y + 14, P.ORO_TEXTO, ETIQUETA)
        if not c.esta_libre():
            escribir(sup, "OCUPADA", caja.right - 18, caja.y + 14, P.ROJO, ETIQUETA, "der")
        y = caja.y + 48
        for tipo, datos in TROPAS.items():
            bloqueada = aldea.nivel < datos["nivel"]
            puede = c.esta_libre() and not bloqueada and etnia.trufas >= datos["coste"]
            boton = ui.Boton((caja.x + 12, y, caja.w - 24, 34), tipo, lambda t=tipo: self.p.entrenar(t), P.BOTON, puede,
                             precio=datos["coste"], nota=f"NIVEL {datos['nivel']}" if bloqueada else None)
            if boton.contiene(raton):
                self.tipo_señalado = tipo
            self.botones.append(boton)
            y += 38
        maximo = aldea.nivel >= NIVEL_MAXIMO
        self.botones.append(ui.Boton((caja.x + 12, y + 4, caja.w - 24, 34), "Mejorar aldea", self.p.mejorar, P.BOTON_ORO,
                                     not maximo and etnia.trufas >= aldea.coste_mejora(),
                                     precio=None if maximo else aldea.coste_mejora(), nota="MÁXIMO" if maximo else None))

    def _boton_turno(self, sup, turno_humano):
        yo = self.p.humano.etnia
        color = P.BOTON_VERDE
        if turno_humano and all(t.ha_hecho_algo for t in yo.tropas):      # ya no queda nada: el botón llama la atención
            color = P.mezclar(P.BOTON_VERDE, P.ORO, 0.3 + 0.3 * math.sin(self.p.mundo.tiempo * 6))
        self.botones.append(ui.Boton((ANCHO // 2 - 130, ALTO - 70, 260, 54), "TERMINAR TURNO", self.p.terminar_turno,
                                     color, turno_humano, fuente=texto.BOTON_GRANDE))

    def _avisos(self, sup):
        for i, (mensaje, color, resto) in enumerate(self.avisos):
            imagen = texto.render(mensaje, CUERPO, color)
            w = imagen.get_width() + 40
            caja = pygame.Rect(ANCHO // 2 - w // 2, 70 + i * 44, w, 38)
            ui.panel(sup, caja, corte=8)
            sup.blit(imagen, (caja.x + 20, caja.y + 6))

    def _cinta(self, sup):
        if not self.cinta:
            return
        mensaje, color, resto = self.cinta
        avance = min(1.0, (1.6 - resto) / 0.25, resto / 0.25)            # entra y sale deslizando
        suave = 1 - (1 - avance) ** 3
        imagen = texto.render(mensaje, TITULO, color)
        w = imagen.get_width() + 140
        x = ANCHO // 2 - w // 2 + int((1 - suave) * 500) * (1 if resto > 0.8 else -1)
        ui.panel(sup, (x, ALTO // 2 - 60, w, 96), corte=18)
        pygame.draw.polygon(sup, color, [(x + 30, ALTO // 2 - 48), (x + w - 30, ALTO // 2 - 48),
                                         (x + w - 40, ALTO // 2 - 42), (x + 40, ALTO // 2 - 42)])
        sup.blit(imagen, (x + 70, ALTO // 2 - 36))
