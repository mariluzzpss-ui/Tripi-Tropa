"""Pantalla de inicio: título, elección de civilización y botón de jugar."""
import math
import types

import pygame

from config import ANCHO, ALTO, ETNIAS, TAMAÑO_MAPA
from modelo.tablero import Tablero
from vista import paleta as P
from vista import sprites, texto, ui
from vista.mundo import Mundo

DESCRIPCION = {
    "Romanos": "Legiones de hierro",
    "Vikingos": "Furia del norte",
    "Egipcios": "Oro del desierto",
    "Samuráis": "Honor y acero",
}


class Menu:
    def __init__(self, eleccion="Romanos"):
        self.eleccion = eleccion
        self.siguiente = None
        self.tiempo = 0.0
        tablero = Tablero(TAMAÑO_MAPA)                      # una isla de adorno para el fondo
        tablero.generar_mapa()
        self.mundo = Mundo(types.SimpleNamespace(tablero=tablero))
        self.velo = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        self.velo.fill((14, 12, 34, 120))
        ancho, hueco = 250, 22
        x0 = ANCHO // 2 - (len(ETNIAS) * ancho + (len(ETNIAS) - 1) * hueco) // 2
        self.tarjetas = [pygame.Rect(x0 + i * (ancho + hueco), 250, ancho, 270) for i in range(len(ETNIAS))]
        self.boton = ui.Boton((ANCHO // 2 - 150, 586, 300, 62), "¡A JUGAR!", self._jugar, P.BOTON_VERDE, fuente=texto.BOTON_GRANDE)

    def _jugar(self):
        from vista.partida import Partida
        self.siguiente = Partida(self.eleccion)

    def clic(self, pos, boton):
        if boton != 1:
            return
        if self.boton.contiene(pos):
            self.boton.pulsar()
        for etnia, rect in zip(ETNIAS, self.tarjetas):
            if rect.collidepoint(pos):
                self.eleccion = etnia

    def tecla(self, tecla):
        if tecla == pygame.K_RETURN:
            self._jugar()
        elif tecla == pygame.K_ESCAPE:
            pygame.event.post(pygame.event.Event(pygame.QUIT))
        elif tecla in (pygame.K_LEFT, pygame.K_RIGHT):
            paso = 1 if tecla == pygame.K_RIGHT else -1
            self.eleccion = ETNIAS[(ETNIAS.index(self.eleccion) + paso) % len(ETNIAS)]

    def actualizar(self, dt, raton):
        self.tiempo += dt
        self.mundo.actualizar(dt)

    def dibujar(self, sup, raton):
        self.mundo.dibujar(sup, {}, None)
        sup.blit(self.velo, (0, 0))
        self._titulo(sup)
        for etnia, rect in zip(ETNIAS, self.tarjetas):
            self._tarjeta(sup, etnia, rect, raton)
        texto.escribir(sup, "Captura aldeas  ·  Entrena tropas con trufas  ·  Alíate... o traiciona",
                       ANCHO // 2, 540, P.CREMA, texto.CUERPO, "centro")
        self.boton.dibujar(sup, raton)
        texto.escribir(sup, "ENTER: jugar    ←  →: elegir civilización    M: sonido", ANCHO // 2, 676, P.GRIS, texto.PEQUENA, "centro")

    def _titulo(self, sup):
        palabra = "TRIPI TROPA"
        anchos = [texto.ancho(letra, texto.LOGO) for letra in palabra]
        x = ANCHO // 2 - sum(anchos) // 2
        for i, letra in enumerate(palabra):
            y = 44 + math.sin(self.tiempo * 2.2 + i * 0.5) * 7
            for capa in range(7, 0, -1):                      # letras con volumen (extruidas)
                texto.escribir(sup, letra, x + capa * 0.6, y + capa, P.oscurecer(P.ORO, 0.35 + capa * 0.05), texto.LOGO, sombra=False)
            texto.escribir(sup, letra, x, y, P.ORO_TEXTO, texto.LOGO, sombra=False)
            x += anchos[i]
        texto.escribir(sup, "Estrategia por turnos entre grandes civilizaciones", ANCHO // 2, 186, P.CREMA, texto.CUERPO, "centro")

    def _tarjeta(self, sup, etnia, rect, raton):
        elegida = etnia == self.eleccion
        encima = rect.collidepoint(raton)
        color = P.COLOR_ETNIA[etnia]
        r = rect.move(0, -8 if elegida else (-3 if encima else 0))
        ui.panel(sup, r, P.mezclar(P.PANEL, color, 0.25) if elegida else P.PANEL, corte=16)
        if elegida:
            pygame.draw.lines(sup, P.ORO_TEXTO, True, [(r.x + 16, r.y + 2), (r.right - 16, r.y + 2), (r.right - 2, r.y + 16),
                                                     (r.right - 2, r.bottom - 16), (r.right - 16, r.bottom - 2), (r.x + 16, r.bottom - 2),
                                                     (r.x + 2, r.bottom - 16), (r.x + 2, r.y + 16)], 3)
        base_x, base_y = r.centerx, r.y + 150
        sprites.dibujar(sup, "casillas/llanura_1", base_x, base_y + 16)
        salto = abs(math.sin(self.tiempo * 4)) * 8 if (elegida or encima) else 0
        if elegida:
            anillo = sprites.tintado("efectos/anillo", P.ORO_TEXTO)
            anillo.set_alpha(int(180 + 70 * math.sin(self.tiempo * 5)))
            sup.blit(pygame.transform.smoothscale(anillo, (90, 45)), (base_x - 45, base_y - 22))
        sprites.dibujar(sup, sprites.nombre_tropa("Campeón", etnia), base_x, base_y - salto)
        texto.escribir(sup, etnia.upper(), r.centerx, r.y + 200, P.aclarar(color, 0.3), texto.ETIQUETA, "centro")
        texto.escribir(sup, DESCRIPCION[etnia], r.centerx, r.y + 230, P.GRIS, texto.CUERPO, "centro")
