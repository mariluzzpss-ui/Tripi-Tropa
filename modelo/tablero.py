import random
from collections import deque

from config import CAMINABLES
from modelo.casilla import Casilla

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

    # ---------- generación del mapa ----------
    def generar_mapa(self):
        n = self.tamaño
        centro = (n - 1) / 2
        # 1) Una isla redondeada: las esquinas y bordes son mar
        for c in self.todas():
            lejos = ((c.x - centro) ** 2 + (c.y - centro) ** 2) ** 0.5
            if lejos > n / 2 + random.uniform(-0.6, 0.4):
                c.tipo = "agua"
        # 2) Lagos, montañas y bosques en manchas aleatorias
        self._manchas("agua", cuantas=3, tamaño=(2, 4))
        self._manchas("montaña", cuantas=5, tamaño=(1, 3))
        self._manchas("bosque", cuantas=8, tamaño=(2, 5))
        # 3) Toda la tierra debe estar conectada
        self._quitar_islas_sueltas()

    def _manchas(self, tipo, cuantas, tamaño):
        for _ in range(cuantas):
            llanuras = [c for c in self.todas() if c.tipo == "llanura"]
            mancha = [random.choice(llanuras)]
            for _ in range(random.randint(*tamaño) - 1):
                vecina = random.choice(self.vecinas(random.choice(mancha)))
                if vecina.tipo == "llanura" and vecina not in mancha:
                    mancha.append(vecina)
            for c in mancha:
                c.tipo = tipo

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
