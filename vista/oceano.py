"""Todo lo que rodea a la isla: el mar low poly animado, la costa (aguas poco profundas
y espuma) y las nubes que pasan por encima."""
import math
import random

import pygame

from config import ANCHO, ALTO
from vista import paleta as P
from vista import sprites
from vista.isometrico import a_pantalla, rombo, PIXELES_POR_ALTURA

NIVEL_AGUA = -0.09                        # el agua queda un poco por debajo de la tierra
LUZ = (0.30, 0.55, 0.78)
_largo = math.sqrt(sum(c * c for c in LUZ))
LUZ = tuple(c / _largo for c in LUZ)
AGUA_OSCURA = (30, 92, 150)


class Oceano:
    """Malla de triángulos cuyos vértices suben y bajan como olas.
    Cada triángulo se pinta de un solo color según cómo le da la luz: eso es el estilo low poly."""

    def __init__(self):
        self.vertices = {}                    # (i, j) -> punto de pantalla de la esquina de casilla
        for i in range(-16, 30):
            for j in range(-16, 30):
                x, y = a_pantalla(i - 0.5, j - 0.5)
                if -140 < x < ANCHO + 140 and -100 < y < ALTO + 100:
                    self.vertices[(i, j)] = (x, y)
        self.triangulos = []
        for (i, j) in self.vertices:
            if all(v in self.vertices for v in ((i + 1, j), (i, j + 1), (i + 1, j + 1))):
                self.triangulos.append(((i, j), (i + 1, j), (i + 1, j + 1)))
                self.triangulos.append(((i, j), (i + 1, j + 1), (i, j + 1)))

    def dibujar(self, sup, tiempo):
        sup.fill(P.MAR_PROFUNDO)
        alto = {}
        for (i, j) in self.vertices:
            alto[(i, j)] = (NIVEL_AGUA + 0.05 * math.sin(tiempo * 1.1 + i * 0.9 + j * 0.35)
                            + 0.03 * math.sin(tiempo * 1.7 - j * 1.2 + i * 0.5))
        for a, b, c in self.triangulos:
            # normal del triángulo (producto vectorial de dos lados)
            ux, uy, uz = b[0] - a[0], b[1] - a[1], alto[b] - alto[a]
            vx, vy, vz = c[0] - a[0], c[1] - a[1], alto[c] - alto[a]
            nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
            if nz < 0:
                nx, ny, nz = -nx, -ny, -nz
            luz = (nx * LUZ[0] + ny * LUZ[1] + nz * LUZ[2]) / math.sqrt(nx * nx + ny * ny + nz * nz)
            t = max(0.0, min(1.0, (luz - 0.70) / 0.14))
            color = P.mezclar(AGUA_OSCURA, P.AGUA_CLARA, t) if luz < 0.835 else P.aclarar(P.AGUA_CLARA, 0.35)
            puntos = [(self.vertices[k][0], self.vertices[k][1] - alto[k] * PIXELES_POR_ALTURA) for k in (a, b, c)]
            pygame.draw.polygon(sup, color, puntos)


class Costa:
    """Agua turquesa poco profunda y dos anillos de espuma que van y vienen alrededor de la isla."""

    def __init__(self, tablero):
        tierra = [c for c in tablero.todas() if c.tipo != "agua"]
        self.bajos = self._halo(tierra, 1.9, (110, 222, 214), 12)
        self.espumas = [self._halo(tierra, escala, (255, 255, 255), 6) for escala in (1.2, 1.42)]

    @staticmethod
    def _halo(casillas, escala, color, desenfoque):
        capa = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        capa.fill(color + (0,))
        for c in casillas:
            x, y = a_pantalla(c.x, c.y)
            pygame.draw.polygon(capa, color + (255,), rombo(x, y + 6, escala))
        pequena = pygame.transform.smoothscale(capa, (ANCHO // desenfoque, ALTO // desenfoque))
        return pygame.transform.smoothscale(pequena, (ANCHO, ALTO))

    def dibujar(self, sup, tiempo):
        self.bajos.set_alpha(130)
        sup.blit(self.bajos, (0, 0))
        for k, espuma in enumerate(self.espumas):
            espuma.set_alpha(int(70 + 60 * math.sin(tiempo * 1.5 - k * 1.6)))
            sup.blit(espuma, (0, 0))


class Nubes:
    """Unas pocas nubes que cruzan la pantalla despacio, con su sombra en el suelo."""

    def __init__(self, cuantas=3):
        azar = random.Random(4)
        self.nubes = [[azar.uniform(0, ANCHO), azar.uniform(60, ALTO - 260), azar.uniform(8, 16), f"decorado/nube_{i % 3 + 1}"]
                      for i in range(cuantas)]
        self.sombras = {}
        for i in range(1, 4):
            nombre = f"decorado/nube_{i}"
            silueta = pygame.mask.from_surface(sprites.imagen(nombre)).to_surface(setcolor=(12, 24, 44, 255), unsetcolor=(12, 24, 44, 0))
            w, h = silueta.get_size()
            plana = pygame.transform.smoothscale(silueta, (w // 6, h // 10))
            self.sombras[nombre] = pygame.transform.smoothscale(plana, (w, int(h * 0.6)))

    def actualizar(self, dt):
        for nube in self.nubes:
            nube[0] += nube[2] * dt
            if nube[0] > ANCHO + 260:
                nube[0] = -260

    @staticmethod
    def _transparencia(x, y):
        """Sobre el centro (donde se juega) las nubes casi desaparecen para no tapar nada."""
        lejos = math.hypot((x - ANCHO / 2) / (ANCHO / 2), (y + 60 - ALTO / 2) / (ALTO / 2))
        return max(0.0, min(1.0, (lejos - 0.45) / 0.5))

    def dibujar_sombras(self, sup):
        for x, y, _, nombre in self.nubes:
            sombra = self.sombras[nombre]
            sombra.set_alpha(int(15 + 45 * self._transparencia(x, y)))
            sup.blit(sombra, (x - sombra.get_width() // 2 + 70, y + 190))

    def dibujar(self, sup):
        for x, y, _, nombre in self.nubes:
            imagen = sprites.imagen(nombre)
            imagen.set_alpha(int(25 + 190 * self._transparencia(x, y)))
            sup.blit(imagen, (x - imagen.get_width() // 2, y))
