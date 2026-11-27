"""La pantalla de juego: recibe el ratón, avanza los turnos y dibuja todo."""
import math
import random

import pygame

import eventos
from config import ANCHO, ALTO
from modelo.juego import Juego
from vista import dialogo, paleta as P, sonido, sprites, texto, ui
from vista.hud import Hud
from vista.isometrico import a_casilla
from vista.mundo import Mundo

# Qué sonido acompaña a cada aviso del modelo
SONIDOS = {"mover": "paso", "ataque": "golpe", "muerte": "muerte", "captura": "captura",
           "entrenar": "entrenar", "mejora": "mejora", "alianza": "alianza", "ruptura": "ruptura"}


class Partida:
    def __init__(self, tipo_humano):
        self.tipo_humano = tipo_humano
        self.juego = Juego(tipo_humano)
        self.juego.iniciar_el_juego()
        self.humano = self.juego.jugadores[0]
        self.humano.preguntar = self.preguntar_alianza
        self.mundo = Mundo(self.juego)
        self.hud = Hud(self)
        self.capa = pygame.Surface((ANCHO, ALTO))
        self.sel = None              # casilla seleccionada
        self.cursor = None           # casilla bajo el ratón
        self.espera = 0.6
        self.fin = None              # None mientras se juega; al acabar: dict con el resultado
        self.siguiente = None
        self.botones_fin = []
        self.hud.poner_cinta("¡TU TURNO!", P.ORO_TEXTO)

    # ---------- acciones del jugador (las llama la interfaz) ----------
    def entrenar(self, tipo):
        if not self.sel.asentamiento.entrenar_tropa(tipo):
            sonido.reproducir("error")

    def mejorar(self):
        if not self.sel.asentamiento.mejorar():
            sonido.reproducir("error")

    def terminar_turno(self):
        self.humano.turno_terminado = True

    def proponer_alianza(self, etnia):
        if not self.humano.solicitar_alianza(etnia):
            self.hud.aviso(f"Los {etnia.tipo} rechazan tu alianza", P.ROJO)
            sonido.reproducir("error")

    def romper_alianza(self, etnia):
        self.humano.etnia.romper_alianza(etnia)

    def preguntar_alianza(self, etnia):
        """El modelo llama aquí cuando un bot propone una alianza a la persona."""
        return dialogo.preguntar("PROPUESTA DE ALIANZA", f"Los {etnia.tipo} quieren aliarse contigo.", etnia.tipo)

    # ---------- entrada ----------
    def clic(self, pos, boton):
        sonido.reproducir("clic")
        if self.fin:
            for b in self.botones_fin:
                if b.contiene(pos):
                    b.pulsar()
            return
        if boton == 3:
            self.sel = None
            return
        if boton != 1 or self.hud.clic(pos):
            return
        c = self._casilla(pos)
        juego = self.juego
        if c and self.sel and self.sel.tropa and self._es_turno_humano() and self.sel.tropa.etnia is self.humano.etnia:
            tropa = self.sel.tropa
            if c in juego.casillas_para_mover(tropa):
                tropa.moverse(c)
                self.sel = c
                return
            if c.tropa in juego.objetivos_de(tropa):
                tropa.atacar(c.tropa)
                self.sel = tropa.casilla if tropa.vida > 0 else None
                return
        self.sel = c if c and c.tipo != "agua" else None

    def tecla(self, tecla):
        if tecla == pygame.K_ESCAPE:
            self.sel = None
        elif tecla in (pygame.K_RETURN, pygame.K_n) and self._es_turno_humano():
            self.terminar_turno()
        elif tecla == pygame.K_m:
            sonido.alternar()

    def _casilla(self, pos):
        return self.juego.tablero.get_casilla(*a_casilla(*pos))

    def _es_turno_humano(self):
        return self.juego.get_jugador_actual() is self.humano and not self.fin

    # ---------- avance del juego ----------
    def actualizar(self, dt, raton):
        for tipo, datos in eventos.recoger():
            self.mundo.reaccionar(tipo, datos)
            self.hud.reaccionar(tipo, datos)
            if tipo in SONIDOS:
                sonido.reproducir(SONIDOS[tipo])
            if tipo == "turno" and datos["etnia"] is self.humano.etnia:
                self.hud.poner_cinta("¡TU TURNO!", P.ORO_TEXTO)
                sonido.reproducir("turno")
        self.cursor = self._casilla(raton)
        if self.cursor and self.cursor.tipo == "agua":
            self.cursor = None
        self.hud.actualizar(dt)
        efectos = self.mundo.efectos
        if efectos.congelado > 0:              # parón de impacto: el golpe "pesa"
            efectos.congelado -= dt
            return
        self.mundo.actualizar(dt)
        if self.fin:
            return
        self._comprobar_final()
        if self.fin:
            return
        acelerar = pygame.key.get_pressed()[pygame.K_SPACE]
        self.espera -= dt * (4 if acelerar else 1)
        if self.espera <= 0 and self.mundo.quieto():
            jugador = self.juego.get_jugador_actual()
            if jugador.jugar_turno():
                self.juego.siguiente_turno()
                self.sel = None
            self.espera = jugador.pausa

    def _comprobar_final(self):
        ganador = self.juego.comprobar_victoria()
        eliminada = self.humano.etnia.esta_eliminada()
        if not ganador and not eliminada:
            return
        gana_humano = ganador is self.humano
        self.fin = {"victoria": gana_humano, "ganador": ganador, "eliminada": eliminada and not ganador}
        sonido.reproducir("victoria" if gana_humano else "derrota")
        if gana_humano:                                         # fiesta: confeti de colores
            colores = list(P.COLOR_ETNIA.values()) + [P.ORO_TEXTO]
            for _ in range(8):
                x, y = random.randint(200, ANCHO - 200), random.randint(100, 300)
                self.mundo.efectos.fragmentos(x, y, colores, 16)
                self.mundo.efectos.chispas(x, y, random.choice(colores), 14, 300, 0.9)
        self.botones_fin = [
            ui.Boton((ANCHO // 2 - 230, ALTO // 2 + 150, 210, 54), "OTRA VEZ", self._otra_vez, P.BOTON_VERDE, fuente=texto.BOTON_GRANDE),
            ui.Boton((ANCHO // 2 + 20, ALTO // 2 + 150, 210, 54), "MENÚ", self._menu, fuente=texto.BOTON_GRANDE),
        ]

    def _otra_vez(self):
        self.siguiente = Partida(self.tipo_humano)

    def _menu(self):
        from vista.menu import Menu
        self.siguiente = Menu(self.tipo_humano)

    # ---------- dibujo ----------
    def dibujar(self, sup, raton):
        self.mundo.dibujar(self.capa, self._resaltos(), self.juego.get_jugador_actual().etnia)
        dx, dy = self.mundo.efectos.desplazamiento()
        if dx or dy:                                            # la sacudida solo mueve el mundo, no la interfaz
            sup.fill(P.MAR_PROFUNDO)
        sup.blit(self.capa, (round(dx), round(dy)))
        self.hud.dibujar(sup, raton)
        if self.fin:
            self._pantalla_final(sup, raton)

    def _resaltos(self):
        resaltos = {}
        if self.cursor and not self.fin:
            resaltos[self.cursor] = "cursor"
        c = self.sel
        if c and not self.fin:
            if c.tropa and c.tropa.etnia is self.humano.etnia and self._es_turno_humano():
                for destino in self.juego.casillas_para_mover(c.tropa):
                    resaltos[destino] = "mover"
                for enemigo in self.juego.objetivos_de(c.tropa):
                    resaltos[enemigo.casilla] = "atacar"
            resaltos[c] = "seleccion"
        return resaltos

    def _pantalla_final(self, sup, raton):
        velo = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        velo.fill((10, 8, 26, 150))
        sup.blit(velo, (0, 0))
        caja = pygame.Rect(ANCHO // 2 - 300, ALTO // 2 - 230, 600, 460)
        ui.panel(sup, caja, corte=22)
        victoria = self.fin["victoria"]
        titulo = "¡VICTORIA!" if victoria else ("TU PUEBLO HA CAÍDO" if self.fin["eliminada"] else "DERROTA")
        color = P.ORO_TEXTO if victoria else P.ROJO
        rebote = math.sin(self.mundo.tiempo * 3) * 4
        texto.escribir(sup, titulo, caja.centerx, caja.y + 26 + rebote, color, texto.TITULO, "centro")
        ganador = self.fin["ganador"]
        if ganador:
            texto.escribir(sup, f"Ganan los {ganador.etnia.tipo}", caja.centerx, caja.y + 92,
                           P.aclarar(P.COLOR_ETNIA[ganador.etnia.tipo], 0.25), texto.CUERPO, "centro")
        cabecera = caja.y + 140
        for etiqueta, x in (("PUEBLO", caja.x + 50), ("ALDEAS", caja.x + 340), ("TROPAS", caja.x + 440), ("PUNTOS", caja.right - 40)):
            texto.escribir(sup, etiqueta, x, cabecera, P.GRIS, texto.PEQUENA, "izq" if etiqueta == "PUEBLO" else "der")
        orden = sorted(self.juego.jugadores, key=lambda j: -j.etnia.puntuacion())
        for i, j in enumerate(orden):
            e, y = j.etnia, cabecera + 32 + i * 40
            caido = e.esta_eliminada()
            sprites.dibujar(sup, sprites.nombre_emblema(e.tipo), caja.x + 36, y + 14)
            texto.escribir(sup, e.tipo, caja.x + 56, y, P.GRIS if caido else P.aclarar(P.COLOR_ETNIA[e.tipo], 0.25), texto.CUERPO)
            texto.escribir(sup, str(len(e.asentamientos)), caja.x + 340, y, P.CREMA, texto.ETIQUETA, "der")
            texto.escribir(sup, str(len(e.tropas)), caja.x + 440, y, P.CREMA, texto.ETIQUETA, "der")
            texto.escribir(sup, str(e.puntuacion()), caja.right - 40, y, P.ORO_TEXTO, texto.ETIQUETA, "der")
        for b in self.botones_fin:
            b.dibujar(sup, raton)
        self.mundo.efectos.dibujar_particulas(sup)
