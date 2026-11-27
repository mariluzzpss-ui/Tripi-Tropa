"""Paso de coordenadas del tablero (x, y) a la pantalla y al revés.

Las casillas son rombos de 96 x 48 píxeles (proporción 2:1, perspectiva isométrica).
Es la misma proyección que usa el generador de sprites, así todo encaja.
"""
import math

from config import ANCHO

MW, MH = 48, 24          # medio ancho y medio alto del rombo
ALTURA = 16              # cuánto sobresale la tierra (la cara de arriba está 16 px más alta)
PIXELES_POR_ALTURA = 58.8  # 1 unidad de altura del mundo 3D en píxeles
ORIGEN_X = ANCHO // 2
ORIGEN_Y = 104


def a_pantalla(x, y):
    """Centro del suelo de la casilla (x, y). Admite decimales (para animar)."""
    return ORIGEN_X + (x - y) * MW, ORIGEN_Y + (x + y) * MH


def a_casilla(px, py):
    """Casilla bajo un punto de la pantalla (se mide sobre la cara superior)."""
    dx = (px - ORIGEN_X) / MW
    dy = (py + ALTURA - ORIGEN_Y) / MH
    return math.floor((dx + dy) / 2 + 0.5), math.floor((dy - dx) / 2 + 0.5)


def rombo(cx, cy, escala=1.0):
    mw, mh = MW * escala, MH * escala
    return [(cx, cy - mh), (cx + mw, cy), (cx, cy + mh), (cx - mw, cy)]
