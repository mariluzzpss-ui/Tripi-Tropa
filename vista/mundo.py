"""Dibuja el mundo (mar, isla, aldeas, tropas, nubes) y anima a las tropas.

Aquí vive lo puramente visual de las tropas: dónde se ven ahora mismo (se deslizan
hacia su casilla dando saltitos), el destello al recibir un golpe, la embestida al
atacar, el rebote al aparecer...
"""
import math

import pygame

from vista import paleta as P
from vista import sprites, terreno, texto
from vista.efectos import Efectos
from vista.isometrico import ALTURA, a_pantalla, rombo
from vista.oceano import Oceano, Costa, Nubes

SOMBRA = pygame.Surface((46, 18), pygame.SRCALPHA)
pygame.draw.ellipse(SOMBRA, (10, 14, 30, 85), SOMBRA.get_rect())
COLOR_RESALTE = {"mover": (255, 255, 255), "atacar": (255, 90, 70), "seleccion": (255, 210, 90)}


class Mundo:
    def __init__(self, juego):
        self.juego = juego
        self.efectos = Efectos()
        self.oceano = Oceano()
        self.costa = Costa(juego.tablero)
        self.nubes = Nubes()
        self.tiempo = 0.0
        self.pos = {}           # Tropa -> [x, y] donde se ve ahora (en casillas, con decimales)
        self.destello = {}      # Tropa -> segundos de silueta blanca
        self.golpe = {}         # Tropa -> [dx, dy, tiempo]: embestida al atacar
        self.aparicion = {}     # Tropa -> tiempo de la animación de aparecer
        self.aterrizaje = {}    # Tropa -> tiempo del "aplastón" al llegar a su casilla

    # ---------- animación ----------
    def actualizar(self, dt):
        self.tiempo += dt
        for tropa, p in self.pos.items():
            ox, oy = tropa.casilla.x - p[0], tropa.casilla.y - p[1]
            distancia = math.hypot(ox, oy)
            if distancia > 0.001:
                paso = min(distancia, 6 * dt)                 # 6 casillas por segundo
                p[0] += ox / distancia * paso
                p[1] += oy / distancia * paso
                if distancia - paso <= 0.001:                  # acaba de llegar: aplastón y polvo
                    self.aterrizaje[tropa] = 0.2
                    x, y = self._punto(tropa.casilla)
                    self.efectos.humo(x, y, 3)
        for tabla in (self.destello, self.aparicion, self.aterrizaje):
            for tropa in list(tabla):
                tabla[tropa] -= dt
                if tabla[tropa] <= 0:
                    del tabla[tropa]
        for tropa in list(self.golpe):
            self.golpe[tropa][2] -= dt
            if self.golpe[tropa][2] <= 0:
                del self.golpe[tropa]
        self.nubes.actualizar(dt)
        self.efectos.actualizar(dt)

    def quieto(self):
        """True si ninguna tropa se está moviendo ni golpeando (para esperar entre acciones)."""
        moviendose = any(math.hypot(t.casilla.x - p[0], t.casilla.y - p[1]) > 0.02
                         for t, p in self.pos.items() if t in t.etnia.tropas)
        return not moviendose and not self.golpe and not self.aparicion

    # ---------- avisos del modelo -> efectos ----------
    def reaccionar(self, tipo, d):
        e = self.efectos
        if tipo == "mover":
            e.humo(*self._punto(d["origen"]), 4)
        elif tipo == "ataque":
            atacante, objetivo = d["atacante"], d["objetivo"]
            ax, ay = self._punto(atacante.casilla)
            ox, oy = self._punto(objetivo.casilla)
            largo = max(1.0, math.hypot(ox - ax, oy - ay))
            self.golpe[atacante] = [(ox - ax) / largo * 22, (oy - ay) / largo * 22, 0.25]
            self.destello[objetivo] = 0.12
            e.chispas(ox, oy - 28, (255, 236, 180), 14, 260, 0.45)
            e.chispas(ox, oy - 28, P.COLOR_ETNIA[objetivo.etnia.tipo], 6, 200, 0.5)
            e.texto(ox, oy - 78, f"-{d['daño']}", P.ROJO)
            e.sacudir(6)
            e.congelar(0.07)
        elif tipo == "muerte":
            x, y = self._punto(d["casilla"])
            color = P.COLOR_ETNIA[d["tropa"].etnia.tipo]
            e.fragmentos(x, y - 24, [color, P.oscurecer(color, 0.3), P.METAL, (236, 196, 156)], 18)
            e.humo(x, y - 10, 8)
            e.anillo(x, y, (255, 255, 255), 0.8)
            e.sacudir(5)
            self.pos.pop(d["tropa"], None)
        elif tipo == "entrenar":
            tropa = d["tropa"]
            self.pos[tropa] = [tropa.casilla.x, tropa.casilla.y]
            self.aparicion[tropa] = 0.45
            x, y = self._punto(tropa.casilla)
            e.rayo(x, y, P.COLOR_ETNIA[tropa.etnia.tipo])
            e.humo(x, y, 6)
            e.destellos(x, y - 20, P.ORO_TEXTO, 8)
        elif tipo == "captura":
            aldea = d["asentamiento"]
            x, y = self._punto(aldea.casilla)
            color = P.COLOR_ETNIA[aldea.etnia.tipo]
            e.anillo(x, y, color, 1.2)
            e.anillo(x, y, (255, 255, 255), 0.8)
            e.rayo(x, y, color)
            e.chispas(x, y - 30, P.ORO_TEXTO, 18, 280, 0.7)
            e.sacudir(5)
        elif tipo == "mejora":
            x, y = self._punto(d["asentamiento"].casilla)
            e.rayo(x, y, P.ORO_TEXTO)
            e.anillo(x, y, P.ORO_TEXTO, 1.1)
            e.destellos(x, y - 20, P.ORO_TEXTO, 18)
        elif tipo == "cura":
            x, y = self._punto(d["tropa"].casilla)
            e.texto(x, y - 78, f"+{d['cantidad']}", P.VERDE)
            e.destellos(x, y - 20, P.VERDE, 8)
        elif tipo == "eliminada":
            e.sacudir(10)

    @staticmethod
    def _punto(casilla):
        """Punto de pantalla donde se apoyan los pies en una casilla."""
        x, y = a_pantalla(casilla.x, casilla.y)
        return x, y - ALTURA

    # ---------- dibujo ----------
    def dibujar(self, sup, resaltos, activo):
        """resaltos: {casilla: 'mover' | 'atacar' | 'seleccion' | 'cursor'}. activo: Etnia que juega."""
        self.oceano.dibujar(sup, self.tiempo)
        self.costa.dibujar(sup, self.tiempo)
        for c in self.juego.tablero.todas():                  # de atrás hacia delante
            if c.tipo == "agua":
                continue
            cx, cy = a_pantalla(c.x, c.y)
            sprites.dibujar(sup, terreno.sprite_casilla(c), cx, cy)
            arriba = cy - ALTURA
            self._resaltar(sup, resaltos.get(c), cx, arriba)
            terreno.dibujar_adornos(sup, c, cx, arriba)
            if c.asentamiento:
                self._dibujar_aldea(sup, c.asentamiento, cx, arriba)
            if c.tropa:
                self._dibujar_tropa(sup, c.tropa, activo, resaltos.get(c) == "seleccion")
        self.nubes.dibujar_sombras(sup)
        self.efectos.dibujar_particulas(sup)
        self.nubes.dibujar(sup)
        sup.blit(sprites.imagen("efectos/vineta"), (0, 0))
        self.efectos.dibujar_textos(sup)

    def _resaltar(self, sup, tipo, cx, cy):
        if tipo is None:
            return
        if tipo == "cursor":
            pygame.draw.lines(sup, P.CREMA, True, rombo(cx, cy, 0.96), 2)
            return
        pulso = 0.5 + 0.5 * math.sin(self.tiempo * 5)
        brillo = sprites.tintado("efectos/resalte", COLOR_RESALTE[tipo])
        brillo.set_alpha(int(120 + 100 * pulso))
        sup.blit(brillo, (cx - 48, cy - 24))
        pygame.draw.lines(sup, COLOR_RESALTE[tipo], True, rombo(cx, cy, 0.92), 2)

    def _dibujar_aldea(self, sup, aldea, cx, cy):
        etnia = aldea.etnia.tipo if aldea.etnia else None
        nombre = sprites.nombre_aldea(etnia, aldea.nivel)
        sprites.dibujar(sup, nombre, cx, cy)
        punto = sprites.bandera(nombre)
        if etnia and punto:                                   # bandera ondeando en lo más alto
            x, y = cx + punto[0], cy + punto[1]
            pygame.draw.line(sup, P.CONTORNO, (x, y + 4), (x, y - 26), 3)
            pygame.draw.line(sup, P.MADERA, (x - 1, y + 3), (x - 1, y - 25), 1)
            color = P.COLOR_ETNIA[etnia]
            arriba, abajo = [], []
            for i in range(6):
                onda = math.sin(self.tiempo * 6 - i * 0.9) * 2.5 * (i / 5)
                arriba.append((x + 1 + i * 4, y - 26 + onda))
                abajo.append((x + 1 + i * 4, y - 14 + onda - i * 0.4))
            pygame.draw.polygon(sup, color, arriba + abajo[::-1])
            pygame.draw.polygon(sup, P.oscurecer(color, 0.3), abajo[2:][::-1] + [(p[0], p[1] - 5) for p in abajo[2:]])

    def _dibujar_tropa(self, sup, tropa, activo, seleccionada):
        px, py = self.pos.setdefault(tropa, [tropa.casilla.x, tropa.casilla.y])
        x, y = a_pantalla(px, py)
        y -= ALTURA
        moviendose = math.hypot(tropa.casilla.x - px, tropa.casilla.y - py) > 0.02
        cansada = tropa.ha_hecho_algo and tropa.etnia is activo
        if moviendose:
            salto = abs(math.sin(self.tiempo * 13)) * 16
        elif cansada:
            salto = 0
        else:
            salto = (math.sin(self.tiempo * 3 + tropa.casilla.x * 1.7 + tropa.casilla.y) + 1) * 1.5   # respira
        if tropa in self.golpe:
            gx, gy, resto = self.golpe[tropa]
            avance = math.sin(min(1, resto / 0.25) * math.pi)
            x, y = x + gx * avance, y + gy * avance
        ancho, alto = 1.0, 1.0
        if tropa in self.aterrizaje:                          # aplastón al aterrizar
            k = self.aterrizaje[tropa] / 0.2
            ancho, alto = 1 + 0.14 * k, 1 - 0.18 * k
        if tropa in self.aparicion:                           # aparece con un rebote
            p = 1 - self.aparicion[tropa] / 0.45
            rebote = 1 - math.cos(p * math.pi * 2.5) * (1 - p) ** 2
            ancho, alto = ancho * rebote, alto * rebote
        sombra = pygame.transform.smoothscale(SOMBRA, (int(46 * (1 - salto / 50)), int(18 * (1 - salto / 50))))
        sup.blit(sombra, (x - sombra.get_width() // 2, y - sombra.get_height() // 2))
        if seleccionada:
            anillo = sprites.tintado("efectos/anillo", P.ORO_TEXTO)
            anillo.set_alpha(int(170 + 80 * math.sin(self.tiempo * 6)))
            pequeno = pygame.transform.smoothscale(anillo, (78, 39))
            sup.blit(pequeno, (x - 39, y - 20))
        estado = "flash" if tropa in self.destello else ("agotada" if cansada else "normal")
        imagen = sprites.tropa(tropa.tipo, tropa.etnia.tipo, estado)
        ax, ay = sprites.ancla(sprites.nombre_tropa(tropa.tipo, tropa.etnia.tipo))
        if (ancho, alto) != (1.0, 1.0) and ancho > 0.05 and alto > 0.05:
            imagen = pygame.transform.smoothscale(imagen, (int(imagen.get_width() * ancho), int(imagen.get_height() * alto)))
            ax, ay = ax * ancho, ay * alto
        sup.blit(imagen, (round(x - ax), round(y - salto - ay)))
        self._vida(sup, x - 26, y + 2, tropa)

    @staticmethod
    def _vida(sup, x, y, tropa):
        """Círculo con la vida, como en los juegos de tablero."""
        proporcion = tropa.vida / tropa.vida_max
        color = P.VERDE if proporcion > 0.6 else (P.ORO_TEXTO if proporcion > 0.3 else P.ROJO)
        pygame.draw.circle(sup, P.PANEL_BORDE, (x, y), 11)
        pygame.draw.circle(sup, color, (x, y), 10)
        pygame.draw.circle(sup, P.PANEL, (x, y), 8)
        numero = texto.render(str(tropa.vida), texto.PEQUENA, P.CREMA, sombra=False)
        sup.blit(numero, (x - numero.get_width() // 2, y - numero.get_height() // 2))
