import sys

import pygame

from config import ANCHO, ALTO, FPS
from vista import sonido, sprites
from vista.menu import Menu


def main():
    pygame.init()
    sonido.iniciar()
    ventana = pygame.display.set_mode((ANCHO, ALTO))
    pygame.display.set_caption("Tripi Tropa")
    pygame.mouse.set_visible(False)              # usamos nuestro propio cursor
    reloj = pygame.time.Clock()
    pantalla = Menu()

    while True:
        dt = min(reloj.tick(FPS) / 1000, 0.05)
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if e.type == pygame.MOUSEBUTTONDOWN:
                pantalla.clic(e.pos, e.button)
            if e.type == pygame.KEYDOWN:
                pantalla.tecla(e.key)
        raton = pygame.mouse.get_pos()
        pantalla.actualizar(dt, raton)
        pantalla.dibujar(ventana, raton)
        sprites.dibujar(ventana, "iconos/cursor", *raton)
        pygame.display.flip()
        if pantalla.siguiente:
            pantalla = pantalla.siguiente


if __name__ == "__main__":
    main()
