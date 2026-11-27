"""Fuentes (licencia OFL, ver assets/fonts) y una función para escribir con sombra.

Lilita One: títulos, botones y números.  Kanit: texto normal.
Los textos ya dibujados se guardan en caché para no repetir el trabajo cada fotograma.
"""
import os

import pygame

from vista import paleta as P

RUTA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "fonts")

CUERPO = ("Kanit-Medium.ttf", 17)
PEQUENA = ("Kanit-Medium.ttf", 14)
ETIQUETA = ("LilitaOne-Regular.ttf", 19)
NUMERO = ("LilitaOne-Regular.ttf", 24)
BOTON_GRANDE = ("LilitaOne-Regular.ttf", 26)
TITULO = ("LilitaOne-Regular.ttf", 44)
LOGO = ("LilitaOne-Regular.ttf", 108)

_fuentes = {}
_cache = {}


def _fuente(definicion):
    if definicion not in _fuentes:
        _fuentes[definicion] = pygame.font.Font(os.path.join(RUTA, definicion[0]), definicion[1])
    return _fuentes[definicion]


def ancho(texto, fuente=CUERPO):
    return _fuente(fuente).size(texto)[0]


def alto(fuente=CUERPO):
    return _fuente(fuente).get_height()


def render(texto, fuente=CUERPO, color=P.CREMA, sombra=True):
    """Superficie con el texto (y una sombra suave debajo). Se guarda en caché."""
    clave = (texto, fuente, color, sombra)
    if clave not in _cache:
        if len(_cache) > 800:
            _cache.clear()
        f = _fuente(fuente)
        letras = f.render(texto, True, color)
        if not sombra:
            _cache[clave] = letras
        else:
            caida = max(2, fuente[1] // 12)
            sup = pygame.Surface((letras.get_width() + caida, letras.get_height() + caida), pygame.SRCALPHA)
            sombra_txt = f.render(texto, True, (10, 8, 24))
            sombra_txt.set_alpha(150)
            sup.blit(sombra_txt, (caida, caida))
            sup.blit(letras, (0, 0))
            _cache[clave] = sup
    return _cache[clave]


def escribir(sup, texto, x, y, color=P.CREMA, fuente=CUERPO, ancla="izq", sombra=True):
    """ancla: izq, centro o der. Devuelve el rectángulo ocupado."""
    imagen = render(texto, fuente, color, sombra)
    if ancla == "centro":
        x -= imagen.get_width() // 2
    elif ancla == "der":
        x -= imagen.get_width()
    return sup.blit(imagen, (round(x), round(y)))
