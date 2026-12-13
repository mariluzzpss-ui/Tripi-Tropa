import sys

import pygame

from config import ANCHO, ALTO, FPS
from vista import recursos as R
from vista.pantallas import Menu


def main():
    pygame.mixer.pre_init(44100, -16, 2, 1024)    # sonido estéreo con calidad de CD (para la música)
    pygame.init()
    R.iniciar_sonido()
    ventana = pygame.display.set_mode((ANCHO, ALTO))
    pygame.display.set_caption("Tripi Tropa")
    pygame.mouse.set_visible(False)              # usamos nuestro propio cursor
    lienzo = R.lienzo(ANCHO, ALTO)              # aquí se dibuja todo; al final se copia a la ventana
    reloj = pygame.time.Clock()
    pantalla = Menu()

    while True:
        dt = min(reloj.tick(FPS) / 1000, 0.05)
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if e.type == pygame.MOUSEBUTTONDOWN and e.button in (1, 3):
                pantalla.clic(e.pos, e.button)
            if e.type == pygame.MOUSEBUTTONUP and e.button in (1, 3):
                pantalla.soltar(e.pos, e.button)
            if e.type == pygame.MOUSEWHEEL:              # rueda del ratón o dos dedos en el trackpad
                pantalla.rueda(e.x, e.y)
            if e.type == pygame.KEYDOWN:
                pantalla.tecla(e.key)
        raton = pygame.mouse.get_pos()
        pantalla.actualizar(dt, raton)
        pantalla.dibujar(lienzo, raton)
        R.dibujar(lienzo, "iconos/cursor", *raton)
        ventana.blit(lienzo, (0, 0))
        pygame.display.flip()
        if pantalla.siguiente:
            pantalla = pantalla.siguiente


if __name__ == "__main__":
    main()
