"""Cuadro de Sí / No que detiene el juego hasta que el jugador responde."""
import pygame

from config import ANCHO, ALTO
from vista import paleta as P
from vista import sprites, texto, ui


def preguntar(titulo, mensaje, etnia):
    """Devuelve True si el jugador acepta. Mientras tanto la partida queda congelada."""
    ventana = pygame.display.get_surface()
    fondo = ventana.copy()
    velo = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
    velo.fill((10, 8, 26, 160))
    fondo.blit(velo, (0, 0))
    caja = pygame.Rect(ANCHO // 2 - 280, ALTO // 2 - 120, 560, 240)
    si = ui.Boton((caja.x + 50, caja.bottom - 78, 210, 52), "ACEPTAR", None, P.BOTON_VERDE, fuente=texto.BOTON_GRANDE)
    no = ui.Boton((caja.right - 260, caja.bottom - 78, 210, 52), "RECHAZAR", None, P.BOTON_ROJO, fuente=texto.BOTON_GRANDE)
    reloj = pygame.time.Clock()
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.event.post(e)
                return False
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                if si.contiene(e.pos):
                    return True
                if no.contiene(e.pos):
                    return False
            if e.type == pygame.KEYDOWN:
                if e.key in (pygame.K_RETURN, pygame.K_s):
                    return True
                if e.key in (pygame.K_ESCAPE, pygame.K_n):
                    return False
        raton = pygame.mouse.get_pos()
        ventana.blit(fondo, (0, 0))
        ui.panel(ventana, caja, corte=20)
        pygame.draw.polygon(ventana, P.COLOR_ETNIA[etnia], [(caja.x + 30, caja.y + 10), (caja.right - 30, caja.y + 10),
                                                            (caja.right - 40, caja.y + 16), (caja.x + 40, caja.y + 16)])
        sprites.dibujar(ventana, sprites.nombre_emblema(etnia), caja.centerx, caja.y + 50)
        texto.escribir(ventana, titulo, caja.centerx, caja.y + 70, P.ORO_TEXTO, texto.ETIQUETA, "centro")
        texto.escribir(ventana, mensaje, caja.centerx, caja.y + 104, P.CREMA, texto.CUERPO, "centro")
        si.dibujar(ventana, raton)
        no.dibujar(ventana, raton)
        sprites.dibujar(ventana, "iconos/cursor", *raton)
        pygame.display.flip()
        reloj.tick(30)
