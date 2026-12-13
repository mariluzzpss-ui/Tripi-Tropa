import math
import random
from collections import deque

from config import CAMINABLES, PARTE_DE_MAR, PARTE_DE_MONTAÑA, PARTE_DE_BOSQUE

class Casilla:
    """Una casilla del tablero. Tipos: llanura, bosque, montaña, agua."""

    def __init__(self, x, y, tipo="llanura"):
        self.x = x
        self.y = y
        self.tipo = tipo
        self.tropa = None            # 0..1 tropa encima
        self.asentamiento = None     # 0..1 asentamiento

    def esta_libre(self):
        """Se puede pisar y no hay ninguna tropa."""
        return self.tipo in CAMINABLES and self.tropa is None


# Las 8 direcciones (también en diagonal)
DIRECCIONES = [(-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1)]


class Tablero:
    def __init__(self, tamaño):
        self.tamaño = tamaño
        self.casillas = [[Casilla(x, y) for x in range(tamaño)] for y in range(tamaño)]

    # ---------- consultas básicas ----------
    def get_casilla(self, x, y):
        if 0 <= x < self.tamaño and 0 <= y < self.tamaño:
            return self.casillas[y][x]
        return None

    def todas(self):
        return [c for fila in self.casillas for c in fila]

    def distancia(self, a, b):
        """Distancia en casillas (la diagonal cuenta como 1)."""
        return max(abs(a.x - b.x), abs(a.y - b.y))

    def vecinas(self, casilla):
        vecinas = []
        for dx, dy in DIRECCIONES:
            vecina = self.get_casilla(casilla.x + dx, casilla.y + dy)
            if vecina:
                vecinas.append(vecina)
        return vecinas

    # ---------- caminos (búsqueda en anchura) ----------
    def mapa_de_distancias(self, origen):
        """Pasos hasta cada casilla caminable, ignorando las tropas."""
        pasos = {origen: 0}
        pendientes = deque([origen])
        while pendientes:
            actual = pendientes.popleft()
            for vecina in self.vecinas(actual):
                if vecina.tipo in CAMINABLES and vecina not in pasos:
                    pasos[vecina] = pasos[actual] + 1
                    pendientes.append(vecina)
        return pasos

    def casillas_alcanzables(self, origen, max_pasos):
        """Casillas libres a las que se llega en max_pasos o menos."""
        pasos = {origen: 0}
        pendientes = deque([origen])
        while pendientes:
            actual = pendientes.popleft()
            if pasos[actual] == max_pasos:
                continue
            for vecina in self.vecinas(actual):
                if vecina.esta_libre() and vecina not in pasos:
                    pasos[vecina] = pasos[actual] + 1
                    pendientes.append(vecina)
        return [c for c in pasos if c is not origen]

    # ---------- generación del mapa (procedural) ----------
    # Cada casilla recibe una "altura" hecha con ruido suave (como en Minecraft) a la que se
    # resta más cuanto más cerca del borde está: así sale una isla con costa irregular.
    # Lo más bajo es mar, lo más alto montaña, y otro ruido ("humedad") decide los bosques.
    # La misma semilla da siempre la misma isla.
    def generar_mapa(self, semilla=None):
        azar = random.Random(semilla)
        n = self.tamaño
        centro = (n - 1) / 2
        grande, mediano, humedad = self._rejilla(azar, 5), self._rejilla(azar, 2.5), self._rejilla(azar, 3)
        altura = {}
        for c in self.todas():
            dx, dy = abs(c.x - centro), abs(c.y - centro)
            al_borde = (max(dx, dy) + math.hypot(dx, dy)) / n          # 0 en el centro, 1 en el borde
            relieve = 0.65 * self._ruido(grande, 5, c.x, c.y) + 0.35 * self._ruido(mediano, 2.5, c.x, c.y)
            altura[c] = relieve - 0.8 * al_borde ** 2
        de_bajo_a_alto = sorted(self.todas(), key=lambda c: altura[c])
        mar = int(len(de_bajo_a_alto) * PARTE_DE_MAR)
        tierra = de_bajo_a_alto[mar:]
        for c in de_bajo_a_alto[:mar]:
            c.tipo = "agua"
        for c in tierra[len(tierra) - int(len(tierra) * PARTE_DE_MONTAÑA):]:
            c.tipo = "montaña"
        llanuras = sorted((c for c in tierra if c.tipo == "llanura"), key=lambda c: self._ruido(humedad, 3, c.x, c.y))
        for c in llanuras[len(llanuras) - int(len(llanuras) * PARTE_DE_BOSQUE):]:
            c.tipo = "bosque"
        self._quitar_islas_sueltas()            # toda la tierra debe estar conectada

    def _rejilla(self, azar, celda):
        """Números al azar (de 0 a 1) en una rejilla gruesa: un punto cada 'celda' casillas."""
        lado = int(self.tamaño / celda) + 2
        return [[azar.random() for _ in range(lado)] for _ in range(lado)]

    @staticmethod
    def _ruido(rejilla, celda, x, y):
        """Valor suave en (x, y): mezcla los 4 puntos de la rejilla que lo rodean.
        Cuanto más cerca está de un punto, más se parece a él (interpolación)."""
        gx, gy = x / celda, y / celda
        i, j = int(gx), int(gy)
        fx, fy = gx - i, gy - j
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)       # curva en S: sin esquinas bruscas
        arriba = rejilla[j][i] + (rejilla[j][i + 1] - rejilla[j][i]) * fx
        abajo = rejilla[j + 1][i] + (rejilla[j + 1][i + 1] - rejilla[j + 1][i]) * fx
        return arriba + (abajo - arriba) * fy

    def _quitar_islas_sueltas(self):
        pendientes = {c for c in self.todas() if c.tipo in CAMINABLES}
        mayor = set()
        while pendientes:
            zona = set(self.mapa_de_distancias(next(iter(pendientes))))
            pendientes -= zona
            if len(zona) > len(mayor):
                mayor = zona
        for c in self.todas():
            if c.tipo in CAMINABLES and c not in mayor:
                c.tipo = "agua"
