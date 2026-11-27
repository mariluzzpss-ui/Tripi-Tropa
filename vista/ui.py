"""Piezas de interfaz con estilo low poly: paneles y botones con esquinas cortadas y dos facetas."""
import pygame

from vista import paleta as P
from vista import sprites, texto

_cache = {}


def _chaflan(x, y, w, h, corte):
    return [(x + corte, y), (x + w - corte, y), (x + w, y + corte), (x + w, y + h - corte),
            (x + w - corte, y + h), (x + corte, y + h), (x, y + h - corte), (x, y + corte)]


def _forma(w, h, color, corte, alfa):
    """Dibujo de un panel/botón (se guarda en caché por tamaño y color)."""
    clave = (w, h, color, corte, alfa)
    if clave not in _cache:
        s = pygame.Surface((w + 6, h + 6), pygame.SRCALPHA)
        pygame.draw.polygon(s, (6, 6, 18, 90), _chaflan(3, 5, w, h, corte))                     # sombra
        pygame.draw.polygon(s, P.PANEL_BORDE + (alfa,), _chaflan(0, 0, w, h, corte))
        pygame.draw.polygon(s, color + (alfa,), _chaflan(2, 2, w - 4, h - 4, max(1, corte - 1)))
        franja = min(h // 2, 34)                                                               # faceta de arriba más clara
        arriba = [(2 + corte, 2), (w - 2 - corte, 2), (w - 2, 2 + corte), (w - 2, franja), (2, franja - 4), (2, 2 + corte)]
        pygame.draw.polygon(s, P.aclarar(color, 0.12) + (alfa,), arriba)
        pygame.draw.line(s, P.aclarar(color, 0.35) + (alfa,), (2 + corte, 2), (w - 2 - corte, 2), 2)
        _cache[clave] = s
    return _cache[clave]


def panel(sup, rect, color=P.PANEL, corte=12, alfa=238):
    x, y, w, h = pygame.Rect(rect)
    sup.blit(_forma(w, h, color, corte, alfa), (x, y))


def coste(sup, x_derecha, y_centro, cantidad, color=P.ORO_TEXTO):
    """Dibuja '(trufa) cantidad' alineado a la derecha."""
    numero = texto.escribir(sup, str(cantidad), x_derecha, y_centro - 13, color, texto.ETIQUETA, "der")
    sprites.dibujar(sup, "iconos/trufa", numero.x - 14, y_centro)


class Boton:
    def __init__(self, rect, etiqueta, accion, color=P.BOTON, habilitado=True, precio=None, nota=None, fuente=texto.ETIQUETA):
        self.rect = pygame.Rect(rect)
        self.etiqueta = etiqueta
        self.accion = accion
        self.color = color
        self.habilitado = habilitado
        self.precio = precio
        self.nota = nota
        self.fuente = fuente

    def contiene(self, pos):
        return self.rect.collidepoint(pos)

    def pulsar(self):
        if self.habilitado and self.accion:
            self.accion()

    def dibujar(self, sup, raton):
        encima = self.habilitado and self.contiene(raton)
        apretado = encima and pygame.mouse.get_pressed()[0]
        color = self.color if self.habilitado else P.mezclar(self.color, (70, 70, 84), 0.7)
        if encima:
            color = P.aclarar(color, 0.18)
        r = self.rect.move(0, 2 if apretado else (-1 if encima else 0))
        panel(sup, r, color, corte=8, alfa=255)
        tinta = P.CREMA if self.habilitado else P.GRIS
        y = r.centery - texto.alto(self.fuente) // 2
        if self.precio is None and self.nota is None:
            texto.escribir(sup, self.etiqueta, r.centerx, y, tinta, self.fuente, "centro")
            return
        texto.escribir(sup, self.etiqueta, r.x + 12, y, tinta, self.fuente)
        if self.nota:
            texto.escribir(sup, self.nota, r.right - 10, y, P.ROJO, self.fuente, "der")
        else:
            coste(sup, r.right - 10, r.centery, self.precio, P.ORO_TEXTO if self.habilitado else P.GRIS)
