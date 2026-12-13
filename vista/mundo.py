"""El mundo: proyección isométrica, cámara, mar, costa, casillas con adornos, ciclo de día y noche,
efectos y tropas animadas.

Coordenadas: las casillas (x, y) se pasan a "píxeles del mundo" con a_mundo(). La cámara decide
qué trozo del mundo se ve: pantalla = mundo - esquina de la cámara.
"""
import math
import random

import pygame

from config import ANCHO, ALTO
from vista import recursos as R

MW, MH = 48, 24          # medio ancho y medio alto del rombo
ALTURA = 16              # cuánto sobresale la tierra (la cara de arriba está 16 px más alta)


def a_mundo(x, y):
    """Centro del suelo de la casilla (x, y) en píxeles del mundo. Admite decimales (para animar)."""
    return (x - y) * MW, (x + y) * MH


def a_casilla(wx, wy):
    """Casilla bajo un punto del mundo (se mide sobre la cara superior)."""
    dx = wx / MW
    dy = (wy + ALTURA) / MH
    return math.floor((dx + dy) / 2 + 0.5), math.floor((dy - dx) / 2 + 0.5)


def rombo(cx, cy, escala=1.0):
    mw, mh = MW * escala, MH * escala
    return [(cx, cy - mh), (cx + mw, cy), (cx, cy + mh), (cx - mw, cy)]


class Camara:
    """Qué trozo del mundo se ve. (x, y) = punto del mundo que queda en el centro de la pantalla.
    Al arrastrar se mueve al momento; con mirar() se desliza suavemente hasta un punto."""

    def __init__(self, tablero):
        puntos = [a_mundo(c.x, c.y) for c in tablero.todas() if c.tipo != "agua"]
        xs, ys = [p[0] for p in puntos], [p[1] for p in puntos]
        self.limites = pygame.Rect(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))
        self.x, self.y = self.limites.center
        self.destino = [self.x, self.y]

    def _dentro(self, x, y):
        """El centro de la cámara no puede salirse de la isla (así nunca se pierde de vista)."""
        return (max(self.limites.left, min(self.limites.right, x)),
                max(self.limites.top, min(self.limites.bottom, y)))

    def colocar(self, x, y):
        self.x, self.y = self._dentro(x, y)
        self.destino = [self.x, self.y]

    def mover(self, dx, dy):
        self.colocar(self.x + dx, self.y + dy)

    def mirar(self, x, y):
        self.destino = list(self._dentro(x, y))

    def actualizar(self, dt):
        t = min(1.0, dt * 5)                         # se acerca un poco cada fotograma: movimiento suave
        self.x += (self.destino[0] - self.x) * t
        self.y += (self.destino[1] - self.y) * t
        if math.hypot(self.destino[0] - self.x, self.destino[1] - self.y) < 0.5:
            self.x, self.y = self.destino                 # ya ha llegado: que no tiemble por medio píxel

    def quieta(self):
        """¿Ha llegado ya a donde iba? (los bots esperan a que la cámara llegue para actuar)."""
        return math.hypot(self.destino[0] - self.x, self.destino[1] - self.y) < 6

    def esquina(self):
        """Punto del mundo que cae en la esquina de arriba a la izquierda de la pantalla."""
        return round(self.x - ANCHO / 2), round(self.y - ALTO / 2 - 20)

    def a_pantalla(self, wx, wy):
        ex, ey = self.esquina()
        return wx - ex, wy - ey

    def a_mundo(self, px, py):
        ex, ey = self.esquina()
        return px + ex, py + ey

    def se_ve(self, wx, wy, margen=0):
        px, py = self.a_pantalla(wx, wy)
        return margen <= px <= ANCHO - margen and margen <= py <= ALTO - margen


AGUA_OSCURA = (30, 92, 150)


class Oceano:
    """El mar es una malla de triángulos. Cada triángulo cambia de tono con dos ondas
    (funciones seno) que avanzan con el tiempo: así parece que el agua se mueve.
    Para ir rápido, los triángulos se guardan por filas y solo se pintan las que se ven."""

    def __init__(self, camara):
        azar = random.Random(1)
        zona = camara.limites.inflate(ANCHO + 200, ALTO + 240)        # todo lo que puede llegar a verse
        bordes = [a_casilla(x, y) for x in (zona.left, zona.right) for y in (zona.top, zona.bottom)]
        i0, i1 = min(b[0] for b in bordes) - 1, max(b[0] for b in bordes) + 2
        j0, j1 = min(b[1] for b in bordes) - 1, max(b[1] for b in bordes) + 2
        esquinas = {}                 # (i, j) -> punto del mundo, movido un poco al azar
        for i in range(i0, i1 + 1):
            for j in range(j0, j1 + 1):
                x, y = a_mundo(i - 0.5, j - 0.5)
                esquinas[(i, j)] = (x + azar.uniform(-14, 14), y + azar.uniform(-7, 7))
        self.filas = {}               # fila (cada 48 px de alto) -> [3 puntos, i, j]
        for i in range(i0, i1):
            for j in range(j0, j1):
                a, b, c, d = esquinas[(i, j)], esquinas[(i + 1, j)], esquinas[(i + 1, j + 1)], esquinas[(i, j + 1)]
                if zona.collidepoint(a):
                    fila = self.filas.setdefault(int(a[1] // 48), [])
                    fila.append(([a, b, c], i, j))
                    fila.append(([a, c, d], i + 0.5, j + 0.5))

    def dibujar(self, sup, tiempo, camara):
        sup.fill(R.MAR_PROFUNDO)
        ex, ey = camara.esquina()
        for fila in range(int(ey // 48) - 2, int((ey + ALTO) // 48) + 2):
            for puntos, i, j in self.filas.get(fila, ()):
                if not -120 < puntos[0][0] - ex < ANCHO + 120:
                    continue
                onda = math.sin(tiempo * 1.2 + i * 0.9 + j * 0.3) + math.sin(tiempo * 0.8 - j * 1.1 + i * 0.4)
                brillo = (onda + 2) / 4                                   # de 0 (oscuro) a 1 (claro)
                pygame.draw.polygon(sup, R.mezclar(AGUA_OSCURA, R.AGUA, 0.15 + 0.7 * brillo),
                                    [(x - ex, y - ey) for x, y in puntos])


class Costa:
    """Agua turquesa poco profunda y dos anillos de espuma que van y vienen alrededor de la isla."""

    def __init__(self, tablero, camara):
        self.zona = camara.limites.inflate(260, 260)
        tierra = [c for c in tablero.todas() if c.tipo != "agua"]
        self.bajos = self._halo(tierra, 1.9, (110, 222, 214))
        self.espumas = [self._halo(tierra, 1.2, (255, 255, 255)), self._halo(tierra, 1.42, (255, 255, 255))]

    def _halo(self, casillas, escala, color):
        """Rombos un poco más grandes que la isla, difuminados (se encogen y se vuelven a estirar)."""
        capa = pygame.Surface(self.zona.size, pygame.SRCALPHA)
        for c in casillas:
            x, y = a_mundo(c.x, c.y)
            pygame.draw.polygon(capa, color + (255,), rombo(x - self.zona.x, y - self.zona.y + 6, escala))
        pequena = pygame.transform.smoothscale(capa, (self.zona.w // 8, self.zona.h // 8))
        return pygame.transform.smoothscale(pequena, self.zona.size)

    def dibujar(self, sup, tiempo, camara):
        pos = camara.a_pantalla(self.zona.x, self.zona.y)
        self.bajos.set_alpha(130)
        sup.blit(self.bajos, pos)
        for k, espuma in enumerate(self.espumas):
            espuma.set_alpha(int(70 + 60 * math.sin(tiempo * 1.5 - k * 1.6)))
            sup.blit(espuma, pos)


class Nubes:
    """Tres nubes que cruzan el cielo despacio. Cerca del centro de la pantalla se vuelven
    casi transparentes para no tapar el tablero."""

    def __init__(self):
        azar = random.Random(4)
        self.nubes = [[azar.uniform(0, ANCHO), azar.uniform(60, ALTO - 260), azar.uniform(8, 16), f"decorado/nube_{i + 1}"]
                      for i in range(3)]

    def actualizar(self, dt):
        for nube in self.nubes:
            nube[0] += nube[2] * dt
            if nube[0] > ANCHO + 260:
                nube[0] = -260

    def dibujar(self, sup):
        for x, y, _, nombre in self.nubes:
            lejos = math.hypot(x - ANCHO / 2, y + 60 - ALTO / 2) / (ANCHO / 2)     # 0 en el centro
            imagen = R.imagen(nombre)
            imagen.set_alpha(int(25 + 190 * max(0.0, min(1.0, (lejos - 0.4) * 2))))
            sup.blit(imagen, (x - imagen.get_width() // 2, y))


def _resplandor(radio, color):
    """Mancha de luz redonda (más fuerte en el centro) para sumarla a la imagen de noche."""
    sup = pygame.Surface((radio * 2, radio), 0, 32)
    for r in range(radio, 0, -2):
        fuerza = (1 - r / radio) ** 1.8
        pygame.draw.ellipse(sup, tuple(int(c * fuerza) for c in color), (radio - r, radio / 2 - r / 2, r * 2, r))
    return sup


class Cielo:
    """Ciclo de día y noche. La parte decimal de 'hora' dice el momento del día:
    0 amanece, 0.3 mediodía, 0.65 atardece, 0.8 noche (y 1.0 vuelve a amanecer: otro día).
    Todo el mundo se multiplica por un color (blanco = sin cambios, azul oscuro = noche) y,
    cuando oscurece, se encienden luces cálidas en las aldeas y luciérnagas en los bosques."""

    FASES = [(0.00, (255, 190, 165)), (0.08, (255, 244, 230)), (0.16, (255, 255, 255)), (0.52, (255, 252, 240)),
             (0.62, (255, 196, 140)), (0.69, (196, 140, 170)), (0.76, (104, 116, 186)), (0.93, (96, 110, 182)),
             (1.00, (255, 190, 165))]
    NOMBRES = [(0.06, "AMANECER"), (0.58, "DÍA"), (0.72, "ATARDECER"), (0.97, "NOCHE"), (1.01, "AMANECER")]

    def __init__(self, tablero, hora=0.12):
        self.hora = hora
        self.luz_aldea = [_resplandor(110, (255, 170, 80)), _resplandor(150, (255, 170, 80))]
        self.luz_tropa = _resplandor(46, (255, 160, 80))
        self.luz_bicho = _resplandor(9, (200, 255, 120))
        azar = random.Random(7)
        bosques = [c for c in tablero.todas() if c.tipo == "bosque"]
        self.luciernagas = [(c, azar.uniform(-30, 30), azar.uniform(-12, 8), azar.uniform(0, 6.3))
                            for c in azar.sample(bosques, min(len(bosques), 70))]

    def color(self):
        momento = self.hora % 1
        for (h0, c0), (h1, c1) in zip(self.FASES, self.FASES[1:]):
            if h0 <= momento <= h1:
                return R.mezclar(c0, c1, (momento - h0) / (h1 - h0))
        return (255, 255, 255)

    def noche(self):
        """0 de día ... 1 en plena noche (lo oscuro que está el color de la hora)."""
        r, g, b = self.color()
        return max(0.0, min(1.0, (0.86 - (r + g + b) / 765) / 0.3))

    def nombre(self):
        return next(nombre for hasta, nombre in self.NOMBRES if self.hora % 1 < hasta)

    def avanzar_hacia(self, objetivo, dt):
        """Avanza el reloj (nunca hacia atrás) hasta la hora objetivo, deprisa pero sin saltos."""
        if objetivo > self.hora:
            self.hora = min(objetivo, self.hora + dt * 0.12)

    def dibujar(self, sup, mundo, tiempo):
        tinte = self.color()
        noche = self.noche()
        if tinte != (255, 255, 255):
            sup.fill(tinte, special_flags=pygame.BLEND_RGB_MULT)
        if noche < 0.05:
            return
        camara = mundo.camara
        for c in mundo.juego.tablero.todas():
            px, py = camara.a_pantalla(*mundo.punto(c))
            if not (-160 < px < ANCHO + 160 and -100 < py < ALTO + 100):
                continue
            if c.asentamiento and c.asentamiento.etnia:          # las aldeas encienden sus fuegos
                luz = self.luz_aldea[c.asentamiento.nivel >= 3]
                parpadeo = 0.85 + 0.15 * math.sin(tiempo * 7 + c.x * 3) * math.sin(tiempo * 3.1 + c.y)
                self._sumar(sup, luz, px, py - 12, noche * parpadeo)
            elif c.tropa:                                        # las tropas llevan antorcha
                self._sumar(sup, self.luz_tropa, px, py - 20, noche * 0.8)
        for c, dx, dy, fase in self.luciernagas:
            x, y = camara.a_pantalla(*mundo.punto(c))
            x += dx + math.sin(tiempo * 0.9 + fase) * 12
            y += dy - 18 + math.sin(tiempo * 1.3 + fase * 2) * 8
            brillo = noche * max(0.0, math.sin(tiempo * 2.4 + fase * 3))
            if brillo > 0.05:
                self._sumar(sup, self.luz_bicho, x, y, brillo)
                pygame.draw.circle(sup, R.mezclar((90, 110, 60), (240, 255, 170), brillo), (x, y), 2)

    @staticmethod
    def _sumar(sup, luz, x, y, fuerza):
        """Suma la luz (modo aditivo: aclara lo que hay debajo). fuerza de 0 a 1."""
        if fuerza < 1:
            luz = luz.copy()
            gris = int(255 * fuerza)
            luz.fill((gris, gris, gris), special_flags=pygame.BLEND_RGB_MULT)
        sup.blit(luz, (x - luz.get_width() // 2, y - luz.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)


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
    clave = (c.x, c.y, c.tipo, c.asentamiento is not None)
    if clave not in _adornos:
        _adornos[clave] = _elegir_adornos(c)
    for nombre, dx, dy in _adornos[clave]:
        R.dibujar(sup, nombre, cx + dx, cy + dy)


class Efectos:
    """Partículas, números flotantes, temblor de pantalla y parón de impacto.
    Las partículas guardan su posición en píxeles del MUNDO: así se mueven con la cámara."""

    def __init__(self):
        self.particulas = []      # cada partícula es un diccionario con su "tipo"
        self.textos = []          # [x, y, mensaje, color, edad]
        self.sacudida = 0.0       # fuerza del temblor de pantalla
        self.congelado = 0.0      # segundos de parón al golpear

    def _nueva(self, tipo, x, y, vx=0.0, vy=0.0, vida=1.0, color=(255, 255, 255), gravedad=0, tam=1.0):
        self.particulas.append({"tipo": tipo, "x": x, "y": y, "vx": vx, "vy": vy, "vida": vida, "total": vida,
                                "color": color, "gravedad": gravedad, "tam": tam, "giro": random.uniform(0, 6)})

    # ---------- crear efectos ----------
    def chispas(self, x, y, color, cuantas=12, fuerza=240):
        """Chispas que saltan en todas direcciones y caen."""
        for _ in range(cuantas):
            angulo, rapidez = random.uniform(0, math.tau), random.uniform(0.3, 1) * fuerza
            self._nueva("chispa", x, y, math.cos(angulo) * rapidez, math.sin(angulo) * rapidez * 0.6 - 90,
                        random.uniform(0.3, 0.6), color, gravedad=520, tam=random.uniform(3, 6))

    def destellos(self, x, y, color, cuantas=10):
        """Chispas que suben flotando despacio."""
        for _ in range(cuantas):
            self._nueva("chispa", x + random.uniform(-28, 28), y + random.uniform(-10, 10), random.uniform(-10, 10),
                        -random.uniform(40, 110), random.uniform(0.6, 1.1), color, tam=random.uniform(3, 5))

    def fragmentos(self, x, y, colores, cuantas=14):
        """Trozos triangulares que saltan hacia arriba y caen (al morir una tropa)."""
        for _ in range(cuantas):
            angulo, rapidez = random.uniform(math.pi * 1.1, math.pi * 1.9), random.uniform(120, 300)
            self._nueva("fragmento", x, y, math.cos(angulo) * rapidez, math.sin(angulo) * rapidez,
                        random.uniform(0.5, 0.8), random.choice(colores), gravedad=900, tam=random.uniform(5, 10))

    def humo(self, x, y, cuantas=5):
        for _ in range(cuantas):
            self._nueva("humo", x + random.uniform(-14, 14), y, random.uniform(-25, 25), -random.uniform(10, 35),
                        random.uniform(0.45, 0.8))

    def anillo(self, x, y, color):
        """Una onda que crece en el suelo."""
        self._nueva("anillo", x, y, vida=0.7, color=color)

    def rayo(self, x, y, color):
        """Un rayo de luz que baja del cielo."""
        self._nueva("rayo", x, y, vida=1.0, color=color)

    def texto(self, x, y, mensaje, color):
        self.textos.append([x, y, mensaje, color, 0.0])

    def sacudir(self, fuerza):
        self.sacudida = max(self.sacudida, fuerza)

    def congelar(self, segundos=0.06):
        self.congelado = max(self.congelado, segundos)

    # ---------- actualizar ----------
    def actualizar(self, dt):
        for p in self.particulas:
            p["vida"] -= dt
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
            p["vy"] += p["gravedad"] * dt
            p["giro"] += 8 * dt
        self.particulas = [p for p in self.particulas if p["vida"] > 0]
        for t in self.textos:
            t[4] += dt
            t[1] -= 30 * dt                                   # el número sube
        self.textos = [t for t in self.textos if t[4] < 1.2]
        self.sacudida = max(0.0, self.sacudida - dt * 30)

    def desplazamiento(self):
        """Cuánto mover la pantalla este fotograma para que tiemble."""
        return random.uniform(-1, 1) * self.sacudida, random.uniform(-1, 1) * self.sacudida

    # ---------- dibujar ----------
    def dibujar_particulas(self, sup, camara):
        ex, ey = camara.esquina()
        for p in self.particulas:
            vida = p["vida"] / p["total"]                    # de 1 (acaba de nacer) a 0 (desaparece)
            x, y, color = p["x"] - ex, p["y"] - ey, p["color"]
            if p["tipo"] == "chispa":
                pygame.draw.circle(sup, color, (x, y), p["tam"] * vida + 1)
                pygame.draw.circle(sup, R.aclarar(color, 0.7), (x, y), p["tam"] * vida * 0.5)
            elif p["tipo"] == "fragmento":
                puntos = [(x + math.cos(p["giro"] + k * 2.1) * p["tam"], y + math.sin(p["giro"] + k * 2.1) * p["tam"])
                          for k in range(3)]
                pygame.draw.polygon(sup, color, puntos)
            elif p["tipo"] == "humo":
                nube = R.imagen("efectos/humo")
                nube.set_alpha(int(190 * vida))
                sup.blit(nube, (x - 24, y - 24))
            elif p["tipo"] == "anillo":
                radio = 12 + (1 - vida) * 60
                pygame.draw.ellipse(sup, color, (x - radio, y - radio / 2, radio * 2, radio), max(1, int(5 * vida)))
            elif p["tipo"] == "rayo":
                luz = R.tintado("efectos/rayo", color)
                luz.set_alpha(int(255 * vida))
                sup.blit(luz, (x - 30, y - 250))

    def dibujar_textos(self, sup, camara):
        ex, ey = camara.esquina()
        for x, y, mensaje, color, edad in self.textos:
            imagen = R.render(mensaje, R.NUMERO, color)
            imagen.set_alpha(int(255 * min(1.0, (1.2 - edad) * 3)))     # se desvanece al final
            sup.blit(imagen, (x - ex - imagen.get_width() // 2, y - ey - imagen.get_height() // 2))


class Minimapa:
    """La isla entera en pequeño (arriba a la derecha), con aldeas, tropas y un recuadro
    que marca lo que se ve. Al hacer clic en él, la cámara salta a ese punto."""

    def __init__(self, tablero, camara, ancho=210):
        self.zona = camara.limites.inflate(MW * 2 + 8, MH * 2 + 8)
        self.escala = ancho / self.zona.w
        self.fondo = pygame.Surface((ancho, round(self.zona.h * self.escala)), pygame.SRCALPHA)
        colores = {"llanura": R.HIERBA, "bosque": R.BOSQUE, "montaña": R.ROCA}
        for c in tablero.todas():
            if c.tipo != "agua":
                x, y = self._punto(c)
                pygame.draw.polygon(self.fondo, colores[c.tipo], rombo(x, y, self.escala * 1.08))

    def _punto(self, casilla):
        x, y = a_mundo(casilla.x, casilla.y)
        return (x - self.zona.x) * self.escala, (y - self.zona.y) * self.escala

    def tamaño(self):
        return self.fondo.get_size()

    def dibujar(self, sup, x0, y0, juego, camara):
        sup.blit(self.fondo, (x0, y0))
        for c in juego.tablero.todas():
            x, y = self._punto(c)
            if c.asentamiento:
                color = R.COLOR_ETNIA[c.asentamiento.etnia.tipo] if c.asentamiento.etnia else R.CREMA
                pygame.draw.rect(sup, R.PANEL_BORDE, (x0 + x - 4, y0 + y - 4, 8, 8))
                pygame.draw.rect(sup, color, (x0 + x - 3, y0 + y - 3, 6, 6))
            elif c.tropa:
                pygame.draw.circle(sup, R.COLOR_ETNIA[c.tropa.etnia.tipo], (x0 + x, y0 + y), 2.5)
        ex, ey = camara.esquina()
        vista = pygame.Rect(x0 + (ex - self.zona.x) * self.escala, y0 + (ey - self.zona.y) * self.escala,
                            ANCHO * self.escala, ALTO * self.escala)
        recorte = sup.get_clip()
        sup.set_clip(pygame.Rect(x0, y0, *self.tamaño()))
        pygame.draw.rect(sup, R.CREMA, vista, 1)
        sup.set_clip(recorte)

    def a_mundo(self, x, y):
        """Punto del mundo que corresponde a un punto (x, y) dentro del minimapa."""
        return self.zona.x + x / self.escala, self.zona.y + y / self.escala


VELOCIDAD = 8           # casillas por segundo al moverse
DELANTE = 12            # en una aldea, la tropa se pone 12 px por delante de la casa
SOMBRA = pygame.Surface((46, 18), pygame.SRCALPHA)
pygame.draw.ellipse(SOMBRA, (10, 14, 30, 85), SOMBRA.get_rect())
COLOR_RESALTE = {"mover": (255, 255, 255), "atacar": (255, 90, 70), "seleccion": (255, 210, 90)}


class Mundo:
    def __init__(self, juego, hora=0.12):
        self.juego = juego
        self.camara = Camara(juego.tablero)
        self.efectos = Efectos()
        self.oceano = Oceano(self.camara)
        self.costa = Costa(juego.tablero, self.camara)
        self.nubes = Nubes()
        self.cielo = Cielo(juego.tablero, hora)
        self.minimapa = Minimapa(juego.tablero, self.camara)
        self.tiempo = 0.0
        self.pos = {}           # Tropa -> [x, y] donde se ve ahora (en casillas, con decimales)
        self.destello = {}      # Tropa -> segundos que le quedan de silueta blanca
        self.golpe = {}         # Tropa -> [dx, dy, segundos]: embestida al atacar

    # ---------- animación ----------
    def actualizar(self, dt):
        self.tiempo += dt
        self.camara.actualizar(dt)
        for tropa, p in self.pos.items():                      # cada tropa se acerca a su casilla
            dx, dy = tropa.casilla.x - p[0], tropa.casilla.y - p[1]
            distancia = math.hypot(dx, dy)
            if distancia > 0:
                paso = min(distancia, VELOCIDAD * dt)
                p[0] += dx / distancia * paso
                p[1] += dy / distancia * paso
        for tropa in list(self.destello):
            self.destello[tropa] -= dt
            if self.destello[tropa] <= 0:
                del self.destello[tropa]
        for tropa in list(self.golpe):
            self.golpe[tropa][2] -= dt
            if self.golpe[tropa][2] <= 0:
                del self.golpe[tropa]
        self.nubes.actualizar(dt)
        self.efectos.actualizar(dt)

    def _moviendose(self, tropa):
        p = self.pos.get(tropa)
        return p is not None and math.hypot(tropa.casilla.x - p[0], tropa.casilla.y - p[1]) > 0.02

    def quieto(self):
        """True si ninguna tropa se está moviendo ni golpeando (los bots esperan a esto)."""
        return not self.golpe and not any(self._moviendose(t) for t in self.pos)

    def enfocar(self, casilla, margen=150):
        """Si la casilla queda fuera de la vista (o muy al borde), la cámara va hacia ella."""
        x, y = self.punto(casilla)
        if not self.camara.se_ve(x, y, margen):
            self.camara.mirar(x, y)

    # ---------- avisos del modelo -> efectos ----------
    def reaccionar(self, tipo, d):
        e = self.efectos
        if tipo == "mover":
            e.humo(*self.punto(d["origen"]), 4)
        elif tipo == "ataque":
            atacante, objetivo = d["atacante"], d["objetivo"]
            ax, ay = self.punto(atacante.casilla)
            ox, oy = self.punto(objetivo.casilla)
            largo = max(1.0, math.hypot(ox - ax, oy - ay))
            self.golpe[atacante] = [(ox - ax) / largo * 22, (oy - ay) / largo * 22, 0.25]
            self.destello[objetivo] = 0.12
            e.chispas(ox, oy - 28, (255, 236, 180), 14)
            e.chispas(ox, oy - 28, R.COLOR_ETNIA[objetivo.etnia.tipo], 6)
            e.texto(ox, oy - 78, f"-{d['daño']}", R.ROJO)
            e.sacudir(6)
            e.congelar(0.07)
        elif tipo == "muerte":
            x, y = self.punto(d["casilla"])
            color = R.COLOR_ETNIA[d["tropa"].etnia.tipo]
            e.fragmentos(x, y - 24, [color, R.oscurecer(color, 0.3), R.METAL, (236, 196, 156)], 18)
            e.humo(x, y - 10, 8)
            e.anillo(x, y, (255, 255, 255))
            e.sacudir(5)
            self.pos.pop(d["tropa"], None)
        elif tipo == "entrenar":
            tropa = d["tropa"]
            self.pos[tropa] = [tropa.casilla.x, tropa.casilla.y]
            x, y = self.punto(tropa.casilla)
            e.rayo(x, y, R.COLOR_ETNIA[tropa.etnia.tipo])
            e.humo(x, y, 6)
            e.destellos(x, y - 20, R.ORO_TEXTO, 8)
        elif tipo == "captura":
            aldea = d["asentamiento"]
            x, y = self.punto(aldea.casilla)
            color = R.COLOR_ETNIA[aldea.etnia.tipo]
            e.anillo(x, y, color)
            e.rayo(x, y, color)
            e.chispas(x, y - 30, R.ORO_TEXTO, 18, 280)
            e.sacudir(5)
        elif tipo == "mejora":
            x, y = self.punto(d["asentamiento"].casilla)
            e.rayo(x, y, R.ORO_TEXTO)
            e.anillo(x, y, R.ORO_TEXTO)
            e.destellos(x, y - 20, R.ORO_TEXTO, 18)
        elif tipo == "cura":
            x, y = self.punto(d["tropa"].casilla)
            e.texto(x, y - 78, f"+{d['cantidad']}", R.VERDE)
            e.destellos(x, y - 20, R.VERDE, 8)
        elif tipo == "eliminada":
            e.sacudir(10)

    @staticmethod
    def punto(casilla):
        """Punto del mundo donde se apoyan los pies en una casilla (su cara de arriba)."""
        x, y = a_mundo(casilla.x, casilla.y)
        return x, y - ALTURA

    def casilla_en(self, pos):
        """Casilla bajo el ratón. Tropas y aldeas son altas y tapan las casillas de detrás,
        así que primero se mira si el ratón está encima de su dibujo; si no, el suelo."""
        dibujos = []
        for c in self.juego.tablero.todas():
            if c.asentamiento:
                dueno = c.asentamiento.etnia.tipo if c.asentamiento.etnia else None
                dibujos.append((c.x + c.y, False, c, R.nombre_aldea(dueno, c.asentamiento.nivel)))
            if c.tropa:
                dibujos.append((c.x + c.y, True, c, R.nombre_tropa(c.tropa.tipo, c.tropa.etnia.tipo)))
        dibujos.sort(key=lambda d: d[:2], reverse=True)          # de delante hacia atrás (la tropa antes que su aldea)
        for _, es_tropa, c, nombre in dibujos:
            x, y = self.camara.a_pantalla(*self.punto(c))
            if es_tropa and c.asentamiento:                      # tropa en una aldea
                y += DELANTE
            if R.toca(nombre, x, y, pos):
                return c                                         # encima del dibujo
        return self.casilla_suelo(pos)

    def casilla_suelo(self, pos):
        """Casilla cuyo suelo está bajo el ratón (sin mirar tropas ni aldeas)."""
        return self.juego.tablero.get_casilla(*a_casilla(*self.camara.a_mundo(*pos)))

    # ---------- dibujo ----------
    def dibujar(self, sup, resaltos, activo):
        """resaltos: {casilla: 'mover' | 'atacar' | 'seleccion' | 'cursor'}. activo: Etnia que juega."""
        self.oceano.dibujar(sup, self.tiempo, self.camara)
        self.costa.dibujar(sup, self.tiempo, self.camara)
        vidas = []                                            # los círculos de vida van al final, encima de todo
        for c in self.juego.tablero.todas():                  # de atrás hacia delante
            if c.tipo == "agua":
                continue
            x, y = self.camara.a_pantalla(*self.punto(c))
            if not (-120 < x < ANCHO + 120 and -60 < y < ALTO + 160):     # fuera de la pantalla: no se pinta
                continue
            R.dibujar(sup, sprite_casilla(c), x, y + ALTURA)
            self._resaltar(sup, resaltos.get(c), x, y)
            dibujar_adornos(sup, c, x, y)
            if c.asentamiento:
                self._dibujar_aldea(sup, c.asentamiento, x, y)
            if c.tropa:
                vidas.append(self._dibujar_tropa(sup, c.tropa, activo, resaltos.get(c) == "seleccion"))
        self.nubes.dibujar(sup)
        self.cielo.dibujar(sup, self, self.tiempo)            # tinte de la hora y luces de noche
        for x, y, tropa in vidas:
            self._vida(sup, x, y, tropa)
        self.efectos.dibujar_particulas(sup, self.camara)
        sup.blit(R.imagen("efectos/vineta"), (0, 0))
        self.efectos.dibujar_textos(sup, self.camara)

    def _resaltar(self, sup, tipo, x, y):
        if tipo is None:
            return
        if tipo == "cursor":
            pygame.draw.lines(sup, R.CREMA, True, rombo(x, y, 0.96), 2)
            return
        brillo = R.tintado("efectos/resalte", COLOR_RESALTE[tipo])
        brillo.set_alpha(int(170 + 70 * math.sin(self.tiempo * 5)))     # late suavemente
        sup.blit(brillo, (x - 48, y - 24))
        pygame.draw.lines(sup, COLOR_RESALTE[tipo], True, rombo(x, y, 0.92), 2)

    def _dibujar_aldea(self, sup, aldea, x, y):
        etnia = aldea.etnia.tipo if aldea.etnia else None
        nombre = R.nombre_aldea(etnia, aldea.nivel)
        R.dibujar(sup, nombre, x, y)
        punto = R.bandera(nombre)
        if etnia and punto:                                   # bandera ondeando en lo más alto
            bx, by = x + punto[0], y + punto[1]
            onda = math.sin(self.tiempo * 6 + x) * 2
            pygame.draw.line(sup, R.oscurecer(R.MADERA, 0.4), (bx, by + 2), (bx, by - 22), 2)
            pygame.draw.polygon(sup, R.COLOR_ETNIA[etnia], [(bx + 1, by - 22), (bx + 17, by - 20 + onda),
                                                            (bx + 17, by - 12 + onda), (bx + 1, by - 14)])

    def _dibujar_tropa(self, sup, tropa, activo, seleccionada):
        px, py = self.pos.setdefault(tropa, [tropa.casilla.x, tropa.casilla.y])
        x, y = self.camara.a_pantalla(*a_mundo(px, py))
        y -= ALTURA
        if tropa.casilla.asentamiento:
            y += DELANTE
        if tropa in self.golpe:                               # embestida hacia el enemigo
            gx, gy, resto = self.golpe[tropa]
            avance = math.sin(resto / 0.25 * math.pi)
            x, y = x + gx * avance, y + gy * avance
        if self._moviendose(tropa):
            salto = abs(math.sin(self.tiempo * 13)) * 16      # saltitos al caminar
        else:
            salto = (math.sin(self.tiempo * 3 + tropa.casilla.x + tropa.casilla.y) + 1) * 1.5   # respira
        sup.blit(SOMBRA, (x - 23, y - 9))
        if seleccionada:
            pygame.draw.ellipse(sup, R.ORO_TEXTO, (x - 34, y - 15, 68, 30), 3)
        cansada = tropa.etnia is activo and not self.juego.puede_actuar(tropa)   # más oscura: ya no puede hacer nada
        estado = "flash" if tropa in self.destello else ("agotada" if cansada else "normal")
        R.dibujar(sup, R.nombre_tropa(tropa.tipo, tropa.etnia.tipo), x, y - salto,
                  R.tropa(tropa.tipo, tropa.etnia.tipo, estado))
        return x - 24, y + 4, tropa                           # dónde dibujar luego su círculo de vida

    @staticmethod
    def _vida(sup, x, y, tropa):
        """Círculo con la vida, como en los juegos de mesa."""
        proporcion = tropa.vida / tropa.vida_max
        color = R.VERDE if proporcion > 0.6 else (R.ORO_TEXTO if proporcion > 0.3 else R.ROJO)
        pygame.draw.circle(sup, R.PANEL_BORDE, (x, y), 11)
        pygame.draw.circle(sup, color, (x, y), 10)
        pygame.draw.circle(sup, R.PANEL, (x, y), 8)
        numero = R.render(str(tropa.vida), R.PEQUENA, R.CREMA, sombra=False)
        sup.blit(numero, (x - numero.get_width() // 2, y - numero.get_height() // 2))
