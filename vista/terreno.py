"""Qué sprite de casilla y qué adornos (árboles, rocas, montañas) lleva cada casilla.

Se eligen con un azar fijo por casilla, así cada casilla se ve siempre igual.
"""
import random

from vista import sprites

_adornos = {}
NOMBRE = {"llanura": "llanura", "bosque": "bosque", "montaña": "montana"}


def sprite_casilla(c):
    variante = (c.x * 7 + c.y * 13) % 3 + 1
    return f"casillas/{NOMBRE[c.tipo]}_{variante}"


def _elegir_adornos(c):
    azar = random.Random(c.x * 131 + c.y * 17)
    if c.tipo == "bosque":
        sitios = [(-26, 0), (24, -3), (-6, -12), (10, 9), (-18, 9), (28, 6), (2, -1)]
        elegidos = sorted(azar.sample(sitios, azar.randint(3, 4)), key=lambda s: s[1])
        return [(azar.choice(["decorado/pino_1", "decorado/pino_2", "decorado/pino_3", "decorado/pino_4", "decorado/arbol_1"]), dx, dy)
                for dx, dy in elegidos]
    if c.tipo == "montaña":
        return [(azar.choice(["decorado/monte_1", "decorado/monte_2"]), 0, 2)]
    if c.asentamiento or azar.random() < 0.72:                  # la mayoría de llanuras quedan despejadas
        return []
    dx, dy = azar.choice([(-28, 0), (26, -2), (0, -14), (-14, 9)])
    return [(azar.choice(["decorado/arbol_1", "decorado/arbol_2", "decorado/arbol_3", "decorado/roca_1", "decorado/roca_2"]), dx, dy)]


def dibujar_adornos(sup, c, cx, cy):
    """cy = altura de la cara de arriba de la casilla."""
    if c not in _adornos:
        _adornos[c] = _elegir_adornos(c)
    for nombre, dx, dy in _adornos[c]:
        sprites.dibujar(sup, nombre, cx + dx, cy + dy)
