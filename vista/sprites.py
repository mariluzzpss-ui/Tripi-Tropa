"""Carga de sprites.

Todos los dibujos son imágenes PNG de assets/sprites/ creadas con el script
herramientas/generar_sprites.py. El archivo sprites.json guarda el 'ancla' de cada
imagen: el píxel que hay que poner encima del punto del mapa (por ejemplo, los pies).
"""
import json
import os

import pygame

from vista import paleta as P

RUTA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "sprites")
with open(os.path.join(RUTA, "sprites.json"), encoding="utf-8") as archivo:
    DATOS = json.load(archivo)

_imagenes = {}


def slug(nombre):
    for con, sin in (("á", "a"), ("é", "e"), ("í", "i"), ("ó", "o"), ("ú", "u"), ("ñ", "n")):
        nombre = nombre.lower().replace(con, sin)
    return nombre


def imagen(nombre):
    if nombre not in _imagenes:
        _imagenes[nombre] = pygame.image.load(os.path.join(RUTA, nombre + ".png")).convert_alpha()
    return _imagenes[nombre]


def ancla(nombre):
    return DATOS[nombre]["ancla"]


def dibujar(sup, nombre, x, y):
    """Dibuja el sprite con su ancla en el punto (x, y)."""
    ax, ay = ancla(nombre)
    sup.blit(imagen(nombre), (round(x - ax), round(y - ay)))


# ---------- nombres de cada tipo de sprite ----------
def nombre_tropa(tipo, etnia):
    return f"tropas/{slug(etnia)}_{slug(tipo)}"


def nombre_aldea(etnia, nivel):
    return f"aldeas/{slug(etnia) if etnia else 'neutral'}_{nivel}"


def nombre_emblema(etnia):
    return f"iconos/emblema_{slug(etnia)}"


def bandera(nombre):
    """Punto (relativo al ancla) donde va la bandera de una aldea, o None."""
    if "bandera" not in DATOS[nombre]:
        return None
    (bx, by), (ax, ay) = DATOS[nombre]["bandera"], DATOS[nombre]["ancla"]
    return bx - ax, by - ay


def tropa(tipo, etnia, estado="normal"):
    """Imagen de una tropa. estado: 'normal', 'agotada' (ya actuó) o 'flash' (silueta blanca)."""
    nombre = nombre_tropa(tipo, etnia)
    base = imagen(nombre)
    if estado == "normal":
        return base
    clave = nombre + ":" + estado
    if clave not in _imagenes:
        if estado == "flash":
            _imagenes[clave] = pygame.mask.from_surface(base).to_surface(setcolor=(255, 255, 255, 255),
                                                                         unsetcolor=(0, 0, 0, 0))
        else:
            apagada = base.copy()
            for x in range(apagada.get_width()):
                for y in range(apagada.get_height()):
                    r, g, b, a = apagada.get_at((x, y))
                    if a:
                        gris = (r + g + b) // 3
                        apagada.set_at((x, y), P.oscurecer(P.mezclar((r, g, b), (gris, gris, gris), 0.6), 0.15) + (a,))
            _imagenes[clave] = apagada
    return _imagenes[clave]


def tintado(nombre, color, aditivo=False):
    """Copia de un sprite blanco teñida de un color. aditivo=True la prepara para brillar (BLEND_ADD)."""
    clave = (nombre, color, aditivo)
    if clave not in _imagenes:
        copia = imagen(nombre).copy()
        copia.fill(color + (255,), special_flags=pygame.BLEND_RGBA_MULT)
        _imagenes[clave] = copia.premul_alpha() if aditivo else copia
    return _imagenes[clave]
