"""Genera TODOS los sprites del juego como imágenes PNG en assets/sprites/.

Uso (desde la carpeta del proyecto):
    python herramientas/generar_sprites.py

Cómo funciona (estilo "low poly"):
  1. Cada objeto se modela con figuras 3D sencillas: cajas, prismas, conos, esferas facetadas...
  2. Se proyecta en perspectiva isométrica (la misma que usa el tablero del juego).
  3. Cada cara se pinta de un solo color según cuánto le da la luz (sombreado plano).
     Eso es lo que da el aspecto low poly.
  4. Se dibuja a 4x y se reduce para que los bordes salgan suaves.

El juego solo carga los PNG resultantes y el archivo sprites.json (dónde se apoya
cada imagen). Este script no se usa mientras se juega.
"""
import json
import math
import os
import random
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
from vista import paleta as P  # noqa: E402

SALIDA = os.path.join(RAIZ, "assets", "sprites")
SUPER = 4                                        # supermuestreo (bordes suaves)
ESCALA = 67.88                                   # píxeles por unidad: 1 casilla = 1 unidad
CAMARA = (0.6124, 0.6124, 0.5)                   # dirección hacia la cámara isométrica
LUZ = (0.30, 0.55, 0.78)                         # la luz viene de arriba a la izquierda
L = math.sqrt(sum(c * c for c in LUZ))
LUZ = tuple(c / L for c in LUZ)

METAL, ORO, MADERA, LANA = P.METAL, P.ORO, P.MADERA, (240, 232, 214)
AZUL_LAPIS, OSCURO = (52, 104, 186), (40, 32, 44)
PIEL = {"Romanos": (232, 182, 140), "Vikingos": (242, 200, 160), "Egipcios": (190, 128, 86), "Samuráis": (238, 198, 160)}
PELAJE = {"Romanos": (236, 232, 226), "Vikingos": (150, 102, 66), "Egipcios": (212, 166, 104), "Samuráis": (70, 58, 64)}
TIPOS = ["Guerrero", "Jinete", "Escudero", "Campeón"]
anclas = {}


# ================================================================== matemáticas 3D
def resta(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def cruz(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def punto(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def unitario(a):
    largo = math.sqrt(punto(a, a)) or 1
    return (a[0] / largo, a[1] / largo, a[2] / largo)


def media(puntos):
    n = len(puntos)
    return tuple(sum(p[i] for p in puntos) / n for i in range(3))


def girar(p, eje, grados, origen=(0, 0, 0)):
    a = math.radians(grados)
    co, si = math.cos(a), math.sin(a)
    x, y, z = resta(p, origen)
    if eje == "z":
        x, y = x * co - y * si, x * si + y * co
    elif eje == "y":
        x, z = x * co + z * si, -x * si + z * co
    else:
        y, z = y * co - z * si, y * si + z * co
    return (x + origen[0], y + origen[1], z + origen[2])


# ================================================================== mallas
class Malla:
    """Lista de caras planas. Cada cara: puntos 3D, color, normal (hacia fuera) y si es de doble cara."""

    def __init__(self):
        self.caras = []

    def cara(self, puntos, color, centro, doble=False):
        normal = unitario(cruz(resta(puntos[1], puntos[0]), resta(puntos[2], puntos[0])))
        if punto(normal, resta(media(puntos), centro)) < 0:
            normal = (-normal[0], -normal[1], -normal[2])
        self.caras.append([list(puntos), color, normal, doble])
        return self

    def unir(self, otra):
        self.caras += otra.caras
        return self

    def girar(self, eje, grados, origen=(0, 0, 0)):
        for c in self.caras:
            c[0] = [girar(p, eje, grados, origen) for p in c[0]]
            c[2] = girar(c[2], eje, grados)
        return self

    def mover(self, dx, dy, dz):
        for c in self.caras:
            c[0] = [(x + dx, y + dy, z + dz) for x, y, z in c[0]]
        return self

    def escalar(self, f):
        for c in self.caras:
            c[0] = [(x * f, y * f, z * f) for x, y, z in c[0]]
        return self

    # ---------- figuras ----------
    def caja(self, x0, y0, z0, x1, y1, z1, color, doble=False):
        centro = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
        v = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
        for a, b, c, d in ((0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)):
            self.cara([v[a], v[b], v[c], v[d]], color, centro, doble)
        return self

    def prisma(self, cx, cy, z0, r0, r1, alto, lados, color, giro=0.0, tapa=None):
        """Cilindro (r0 = r1), tronco de cono o cono (r1 = 0)."""
        centro = (cx, cy, z0 + alto / 2)
        angulos = [math.radians(giro) + i * math.tau / lados for i in range(lados)]
        abajo = [(cx + r0 * math.cos(a), cy + r0 * math.sin(a), z0) for a in angulos]
        arriba = [(cx + r1 * math.cos(a), cy + r1 * math.sin(a), z0 + alto) for a in angulos]
        for i in range(lados):
            j = (i + 1) % lados
            if r1 > 0:
                self.cara([abajo[i], abajo[j], arriba[j], arriba[i]], color, centro)
            else:
                self.cara([abajo[i], abajo[j], (cx, cy, z0 + alto)], color, centro)
        if r1 > 0:
            self.cara(arriba, tapa or color, centro)
        self.cara(abajo, color, centro)
        return self

    def esfera(self, cx, cy, cz, r, color, lados=6, anillos=4, achatar=1.0, media_esfera=False):
        centro = (cx, cy, cz)
        tope = anillos // 2 if media_esfera else anillos
        aros = []
        for k in range(tope + 1):
            fi = math.pi * k / anillos
            rr, z = r * math.sin(fi), cz + r * math.cos(fi) * achatar
            aros.append([(cx + rr * math.cos(i * math.tau / lados + k * 0.5),
                          cy + rr * math.sin(i * math.tau / lados + k * 0.5), z) for i in range(lados)])
        for k in range(tope):
            for i in range(lados):
                j = (i + 1) % lados
                if k == 0:
                    self.cara([aros[0][0], aros[1][i], aros[1][j]], color, centro)
                elif k == anillos - 1:
                    self.cara([aros[k][i], aros[k][j], aros[k + 1][0]], color, centro)
                else:
                    self.cara([aros[k][i], aros[k][j], aros[k + 1][j], aros[k + 1][i]], color, centro)
        if media_esfera:
            self.cara(aros[tope], color, centro)
        return self

    def tejado(self, x0, y0, x1, y1, z0, alto, color, eje="x"):
        """Tejado a dos aguas. eje = dirección de la cumbrera."""
        if eje == "x":
            ym = (y0 + y1) / 2
            a, b, c, d = (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)
            e, f = (x0, ym, z0 + alto), (x1, ym, z0 + alto)
            centro = ((x0 + x1) / 2, ym, z0 + alto / 3)
            for cara in ([a, b, f, e], [d, c, f, e], [a, d, e], [b, c, f], [a, b, c, d]):
                self.cara(cara, color, centro)
        else:
            xm = (x0 + x1) / 2
            a, b, c, d = (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)
            e, f = (xm, y0, z0 + alto), (xm, y1, z0 + alto)
            centro = (xm, (y0 + y1) / 2, z0 + alto / 3)
            for cara in ([a, b, f, e], [d, c, f, e], [a, d, e], [b, c, f], [a, b, c, d]):
                self.cara(cara, color, centro)
        return self

    def piramide(self, x0, y0, x1, y1, z0, alto, color):
        cima = ((x0 + x1) / 2, (y0 + y1) / 2, z0 + alto)
        base = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]
        centro = (cima[0], cima[1], z0 + alto / 3)
        for i in range(4):
            self.cara([base[i], base[(i + 1) % 4], cima], color, centro)
        self.cara(base, color, centro)
        return self


# ================================================================== render
def sombrear(color, luz):
    """Más luz -> tono cálido y claro; menos luz -> tono frío y oscuro."""
    t = (luz + 1) / 2
    return P.mezclar(P.oscurecer(color, 0.55), P.aclarar(color, 0.28), t)


def proyectar(p):
    x, y, z = p
    return ((x - y) * 0.70711 * ESCALA, (x + y) * 0.35355 * ESCALA - z * 0.86603 * ESCALA)


def reducir(grande, w, h):
    """Reduce la imagen 4x con alfa premultiplicado (sin halos oscuros en los bordes)."""
    pequena = pygame.transform.smoothscale(grande.premul_alpha(), (w, h))
    salida = pygame.Surface((w, h), pygame.SRCALPHA)
    for x in range(w):
        for y in range(h):
            r, g, b, a = pequena.get_at((x, y))
            if a:
                salida.set_at((x, y), (min(255, r * 255 // a), min(255, g * 255 // a), min(255, b * 255 // a), a))
    return salida


def renderizar(malla, variacion=0.0, semilla=1):
    """Devuelve (imagen, ancla): ancla = píxel donde cae el punto (0, 0, 0) del modelo."""
    azar = random.Random(semilla)
    caras = []
    for puntos, color, normal, doble in malla.caras:
        if punto(normal, CAMARA) <= 1e-4:                     # cara de espaldas: no se ve
            if not doble:
                continue
            normal = (-normal[0], -normal[1], -normal[2])
        tono = sombrear(color, punto(normal, LUZ))
        if variacion:
            tono = tuple(max(0, min(255, int(c + azar.uniform(-variacion, variacion)))) for c in tono)
        caras.append((punto(media(puntos), CAMARA), [proyectar(p) for p in puntos], tono))
    xs = [x for _, ps, _ in caras for x, _ in ps]
    ys = [y for _, ps, _ in caras for _, y in ps]
    ox, oy = math.floor(min(xs)) - 2, math.floor(min(ys)) - 2
    w, h = math.ceil(max(xs)) - ox + 2, math.ceil(max(ys)) - oy + 2
    grande = pygame.Surface((w * SUPER, h * SUPER), pygame.SRCALPHA)
    for _, ps, tono in sorted(caras, key=lambda c: c[0]):       # de lejos a cerca
        pygame.draw.polygon(grande, tono, [((x - ox) * SUPER, (y - oy) * SUPER) for x, y in ps])
    return reducir(grande, w, h), (-ox, -oy)


def guardar(imagen, ancla, nombre, extra=None):
    destino = os.path.join(SALIDA, nombre + ".png")
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    pygame.image.save(imagen, destino)
    anclas[nombre] = {"ancla": list(ancla), **(extra or {})}


def slug(nombre):
    for con, sin in (("á", "a"), ("é", "e"), ("í", "i"), ("ó", "o"), ("ú", "u")):
        nombre = nombre.lower().replace(con, sin)
    return nombre


# ================================================================== casillas
def losa(cima, alto=0.27, semilla=0):
    """Bloque de tierra con la cara superior facetada (8 triángulos)."""
    azar = random.Random(semilla)
    m = Malla()
    r = 0.507
    c = (0, 0, alto + azar.uniform(0.03, 0.08))
    esquinas = [(-r, -r, alto), (r, -r, alto), (r, r, alto), (-r, r, alto)]
    medios = [(0, -r, alto + azar.uniform(-0.02, 0.02)), (r, 0, alto + azar.uniform(-0.02, 0.02)),
              (0, r, alto + azar.uniform(-0.02, 0.02)), (-r, 0, alto + azar.uniform(-0.02, 0.02))]
    abajo = (0, 0, -1)
    for i in range(4):
        m.cara([esquinas[i], medios[i], c], cima, abajo)
        m.cara([medios[i], esquinas[(i + 1) % 4], c], cima, abajo)
    centro = (0, 0, 0)
    franja = alto - 0.05
    for (a, b) in (((r, -r), (r, r)), ((-r, r), (r, r))):     # solo las dos caras que se ven
        m.cara([(a[0], a[1], franja), (b[0], b[1], franja), (b[0], b[1], alto), (a[0], a[1], alto)], P.oscurecer(cima, 0.1), centro)
        m.cara([(a[0], a[1], -0.22), (b[0], b[1], -0.22), (b[0], b[1], franja), (a[0], a[1], franja)], P.TIERRA, centro)
    return m


# ================================================================== decorado
def pino(semilla):
    azar = random.Random(semilla)
    m = Malla()
    verde = P.mezclar(P.BOSQUE, (90, 150, 80), azar.uniform(0, 0.35))
    m.prisma(0, 0, 0, 0.03, 0.03, 0.08, 5, P.oscurecer(MADERA, 0.2))
    for r, z, alto in ((0.16, 0.06, 0.2), (0.125, 0.16, 0.18), (0.085, 0.26, 0.17)):
        m.prisma(0, 0, z, r, 0, alto, 6, verde, giro=azar.uniform(0, 60))
    return m.escalar(azar.uniform(0.85, 1.15))


def arbol(semilla):
    azar = random.Random(semilla)
    m = Malla()
    verde = P.mezclar((112, 170, 70), (170, 190, 70), azar.uniform(0, 0.5))
    m.prisma(0, 0, 0, 0.03, 0.025, 0.14, 5, MADERA)
    m.esfera(0, 0, 0.22, 0.12, verde, lados=6, anillos=4, achatar=0.9)
    m.esfera(0.05, -0.04, 0.29, 0.07, P.aclarar(verde, 0.1), lados=5, anillos=3)
    return m.escalar(azar.uniform(0.9, 1.15))


def roca(semilla):
    azar = random.Random(semilla)
    return Malla().esfera(0, 0, 0.02, azar.uniform(0.05, 0.08), P.ROCA, lados=5, anillos=3, achatar=0.6)


def monte(semilla, grande):
    """Montaña facetada: anillo irregular de vértices + cima, con nieve."""
    azar = random.Random(semilla)
    m = Malla()

    def pico(cx, cy, radio, alto, nieve):
        lados = 6
        base = [(cx + radio * azar.uniform(0.8, 1.1) * math.cos(i * math.tau / lados),
                 cy + radio * azar.uniform(0.8, 1.1) * math.sin(i * math.tau / lados), 0) for i in range(lados)]
        cima = (cx + azar.uniform(-0.03, 0.03), cy + azar.uniform(-0.03, 0.03), alto)
        medio = [(x + (cima[0] - x) * 0.55, y + (cima[1] - y) * 0.55, alto * 0.55 + azar.uniform(-0.02, 0.02)) for x, y, _ in base]
        centro = (cx, cy, alto * 0.3)
        for i in range(lados):
            j = (i + 1) % lados
            m.cara([base[i], base[j], medio[j], medio[i]], P.ROCA, centro)
            m.cara([medio[i], medio[j], cima], P.NIEVE if nieve else P.oscurecer(P.ROCA, 0.05), centro)

    if grande:
        pico(-0.12, 0.1, 0.22, 0.42, False)
        pico(0.05, -0.05, 0.3, 0.68, True)
    else:
        pico(0.0, 0.0, 0.26, 0.45, True)
    return m


def nube(semilla):
    azar = random.Random(semilla)
    m = Malla()
    for _ in range(azar.randint(4, 6)):
        m.esfera(azar.uniform(-0.45, 0.45), azar.uniform(-0.25, 0.25), azar.uniform(0, 0.08),
                 azar.uniform(0.16, 0.28), (248, 250, 255), lados=7, anillos=4, achatar=0.6)
    return m.escalar(2.4)


# ================================================================== soldados
def soldado(etnia, piernas=True, elite=False):
    """Soldado mirando hacia +x (delante), con la izquierda en +y. Pies en z = 0."""
    m = Malla()
    c, piel = P.COLOR_ETNIA[etnia], PIEL[etnia]
    oscuro_c = P.oscurecer(c, 0.45)
    estilo = {
        "Romanos": dict(torso=METAL, falda=c, pierna=piel, calzado=(120, 80, 54), manga=c),
        "Vikingos": dict(torso=c, falda=P.oscurecer(c, 0.2), pierna=(112, 86, 64), calzado=(70, 50, 44), manga=c),
        "Egipcios": dict(torso=piel, falda=LANA, pierna=piel, calzado=ORO, manga=piel),
        "Samuráis": dict(torso=c, falda=P.oscurecer(c, 0.3), pierna=oscuro_c, calzado=LANA, manga=oscuro_c),
    }[etnia]
    if elite:                                                    # capa por detrás
        m.caja(-0.085, -0.11, 0.1, -0.065, 0.11, 0.38, P.oscurecer(c, 0.2))
    if piernas:
        for y0 in (0.012, -0.072):
            m.caja(-0.032, y0, 0.0, 0.032, y0 + 0.06, 0.17, estilo["pierna"])
            m.caja(-0.036, y0 - 0.004, 0.0, 0.046, y0 + 0.064, 0.04, estilo["calzado"])
    m.caja(-0.055, -0.09, 0.12, 0.058, 0.09, 0.21, estilo["falda"])            # falda / faldón
    m.caja(-0.05, -0.085, 0.18, 0.052, 0.085, 0.37, estilo["torso"])           # torso
    for y0 in (0.088, -0.14):                                                   # brazos y manos
        m.caja(-0.03, y0, 0.21, 0.03, y0 + 0.052, 0.36, estilo["manga"])
        m.caja(-0.028, y0 + 0.004, 0.17, 0.03, y0 + 0.048, 0.215, piel)
    m.esfera(0, 0, 0.47, 0.1, piel, lados=7, anillos=4)                         # cabeza
    for y in (0.034, -0.034):                                                   # ojos
        m.caja(0.085, y - 0.01, 0.46, 0.1, y + 0.01, 0.49, OSCURO)

    if etnia == "Romanos":
        for z in (0.23, 0.28, 0.33):                                            # lorica segmentada
            m.caja(0.05, -0.083, z, 0.056, 0.083, z + 0.012, P.oscurecer(METAL, 0.3))
        m.esfera(0, 0, 0.5, 0.108, METAL, lados=7, anillos=4, media_esfera=True)
        m.caja(-0.11, -0.1, 0.42, -0.04, 0.1, 0.51, METAL)                     # cubrenuca
        for y0 in (0.08, -0.105):
            m.caja(0.0, y0, 0.4, 0.07, y0 + 0.025, 0.5, METAL)                  # carrilleras
        m.caja(-0.022, -0.12, 0.59, 0.022, 0.12, 0.64, c)                       # penacho de lado a lado
        m.caja(-0.022, -0.08, 0.62, 0.022, 0.08, 0.68, c)
    elif etnia == "Vikingos":
        m.caja(0.05, -0.086, 0.24, 0.058, 0.086, 0.27, (120, 82, 54))           # cinturón
        m.caja(-0.06, -0.1, 0.34, 0.065, 0.1, 0.39, (214, 200, 176))            # cuello de piel
        m.esfera(0, 0, 0.5, 0.108, METAL, lados=7, anillos=4, media_esfera=True)
        m.caja(0.09, -0.014, 0.44, 0.115, 0.014, 0.53, METAL)                   # nasal
        for lado in (1, -1):                                                    # cuernos
            cuerno = Malla().prisma(0, 0, 0, 0.026, 0, 0.13, 5, LANA).girar("x", -48 * lado)
            m.unir(cuerno.mover(0, 0.09 * lado, 0.55))
        m.caja(0.05, -0.075, 0.36, 0.12, 0.075, 0.45, (214, 128, 54))           # barba
        m.caja(0.06, -0.04, 0.31, 0.11, 0.04, 0.37, (214, 128, 54))
    elif etnia == "Egipcios":
        m.prisma(0, 0, 0.34, 0.11, 0.1, 0.035, 8, ORO)                          # collar de oro
        m.prisma(0, 0, 0.375, 0.09, 0.085, 0.01, 8, AZUL_LAPIS)
        m.caja(0.058, -0.091, 0.19, 0.064, 0.091, 0.215, ORO)                   # cinturón
        m.esfera(0, 0, 0.49, 0.112, ORO, lados=7, anillos=4, media_esfera=True)  # nemes
        m.caja(-0.115, -0.1, 0.33, -0.04, 0.1, 0.5, ORO)
        for y0 in (0.075, -0.12):                                               # bandas rayadas del nemes
            for i, z in enumerate((0.32, 0.36, 0.4, 0.44)):
                m.caja(0.0, y0, z, 0.07, y0 + 0.045, z + 0.04, AZUL_LAPIS if i % 2 else ORO)
        m.caja(0.1, -0.015, 0.54, 0.125, 0.015, 0.59, (220, 62, 52))           # cobra real
    else:
        for z in (0.22, 0.27, 0.32):                                            # cordones de la armadura
            m.caja(0.05, -0.083, z, 0.057, 0.083, z + 0.014, P.aclarar(c, 0.35))
        for y0 in (0.08, -0.165):                                               # hombreras
            m.caja(-0.045, y0, 0.29, 0.045, y0 + 0.085, 0.37, oscuro_c)
        m.esfera(0, 0, 0.5, 0.108, P.oscurecer(c, 0.55), lados=7, anillos=4, media_esfera=True)
        m.prisma(0, 0, 0.42, 0.16, 0.11, 0.08, 8, P.oscurecer(c, 0.15))        # protector de cuello
        for lado in (1, -1):                                                    # cuernos dorados
            hoja = Malla().caja(-0.008, -0.012, 0, 0.008, 0.012, 0.14, ORO).girar("x", -32 * lado)
            m.unir(hoja.mover(0.1, 0.02 * lado, 0.55))
    if elite:
        for y0 in (0.08, -0.17):
            m.caja(-0.05, y0, 0.31, 0.05, y0 + 0.09, 0.39, ORO)                 # hombreras doradas
    return m


def arma(etnia):
    """Arma en la mano derecha (y negativa)."""
    m = Malla()
    y0, y1 = -0.125, -0.1
    if etnia == "Romanos":                                     # gladio
        m.caja(-0.012, y0, 0.215, 0.012, y1, 0.42, METAL)
        m.caja(-0.035, y0 - 0.006, 0.2, 0.035, y1 + 0.006, 0.22, ORO)
        m.caja(-0.01, y0, 0.14, 0.01, y1, 0.2, MADERA)
    elif etnia == "Vikingos":                                  # hacha
        m.caja(-0.011, y0, 0.12, 0.011, y1, 0.5, MADERA)
        m.caja(0.0, y0 - 0.003, 0.4, 0.1, y1 + 0.003, 0.5, METAL)
        m.caja(0.09, y0 - 0.003, 0.37, 0.11, y1 + 0.003, 0.53, P.aclarar(METAL, 0.3))
    elif etnia == "Egipcios":                                  # lanza
        m.prisma(0, -0.112, 0.05, 0.011, 0.011, 0.62, 5, MADERA)
        m.prisma(0, -0.112, 0.67, 0.03, 0, 0.11, 4, ORO)
    else:                                                      # katana
        m.caja(-0.007, y0, 0.225, 0.007, y1, 0.56, METAL)
        m.caja(-0.03, y0 - 0.006, 0.21, 0.03, y1 + 0.006, 0.225, ORO)
        m.caja(-0.01, y0, 0.12, 0.01, y1, 0.21, OSCURO)
    return m


def escudo(etnia):
    """Escudo grande delante del cuerpo (para el Escudero)."""
    m = Malla()
    c = P.COLOR_ETNIA[etnia]
    if etnia == "Romanos":
        m.caja(0.08, -0.08, 0.1, 0.1, 0.13, 0.42, c)
        m.caja(0.1, -0.075, 0.25, 0.106, 0.125, 0.265, ORO)
        m.caja(0.1, 0.017, 0.11, 0.106, 0.033, 0.41, ORO)
        m.esfera(0.105, 0.025, 0.257, 0.035, ORO, lados=6, anillos=3)
    elif etnia == "Vikingos":
        disco = Malla().prisma(0, 0, 0, 0.15, 0.15, 0.015, 12, MADERA).prisma(0, 0, 0.015, 0.13, 0.13, 0.012, 12, c)
        disco.caja(-0.13, -0.014, 0.025, 0.13, 0.014, 0.03, LANA).caja(-0.014, -0.13, 0.025, 0.014, 0.13, 0.03, LANA)
        disco.esfera(0, 0, 0.03, 0.035, METAL, lados=6, anillos=3)
        m.unir(disco.girar("y", 90).mover(0.08, 0.02, 0.27))
    elif etnia == "Egipcios":
        m.caja(0.076, -0.075, 0.1, 0.086, 0.125, 0.43, ORO)
        m.caja(0.086, -0.06, 0.115, 0.098, 0.11, 0.415, (180, 120, 80))
        for y, z in ((0.0, 0.33), (0.06, 0.25), (-0.02, 0.18)):
            m.caja(0.098, y - 0.016, z, 0.103, y + 0.016, z + 0.03, OSCURO)
    else:
        m.caja(0.08, -0.08, 0.07, 0.1, 0.13, 0.45, P.oscurecer(c, 0.25))
        sello = Malla().prisma(0, 0, 0, 0.06, 0.06, 0.008, 10, LANA).prisma(0, 0, 0.008, 0.025, 0.025, 0.006, 10, c)
        m.unir(sello.girar("y", 90).mover(0.1, 0.025, 0.28))
    return m


def estandarte(etnia):
    c = P.COLOR_ETNIA[etnia]
    m = Malla()
    m.prisma(-0.09, 0.07, 0.12, 0.013, 0.013, 0.82, 5, MADERA)
    m.esfera(-0.09, 0.07, 0.95, 0.025, ORO, lados=5, anillos=3)
    m.caja(-0.092, 0.08, 0.66, -0.086, 0.27, 0.92, c, doble=True)
    m.caja(-0.086, 0.15, 0.75, -0.082, 0.2, 0.83, ORO, doble=True)
    return m


def caballo(etnia):
    pelo = PELAJE[etnia]
    oscuro = P.oscurecer(pelo, 0.4)
    c = P.COLOR_ETNIA[etnia]
    m = Malla()
    for x0 in (-0.17, 0.1):                                      # patas
        for y0 in (0.025, -0.068):
            m.caja(x0, y0, 0.0, x0 + 0.045, y0 + 0.043, 0.22, P.oscurecer(pelo, 0.1))
            m.caja(x0 - 0.003, y0 - 0.003, 0.0, x0 + 0.048, y0 + 0.046, 0.04, OSCURO)
    m.caja(-0.21, -0.075, 0.2, 0.18, 0.075, 0.35, pelo)            # cuerpo
    cuello = Malla().caja(-0.05, -0.048, 0.0, 0.05, 0.048, 0.22, pelo).caja(-0.06, -0.02, 0.02, -0.04, 0.02, 0.24, oscuro)
    m.unir(cuello.girar("y", 28).mover(0.15, 0, 0.29))
    m.caja(0.18, -0.045, 0.43, 0.33, 0.045, 0.51, pelo)            # cabeza
    m.caja(0.29, -0.04, 0.42, 0.345, 0.04, 0.48, P.oscurecer(pelo, 0.2))
    for y in (0.025, -0.035):
        m.caja(0.19, y, 0.5, 0.215, y + 0.012, 0.56, pelo)           # orejas
    cola = Malla().caja(-0.02, -0.018, -0.18, 0.02, 0.018, 0.0, oscuro).girar("y", 30)
    m.unir(cola.mover(-0.21, 0, 0.33))
    m.caja(-0.09, -0.082, 0.26, 0.07, 0.082, 0.365, c)              # manta con los colores de su pueblo
    m.caja(-0.092, -0.084, 0.26, 0.072, 0.084, 0.275, ORO)
    return m


def unidad(etnia, tipo):
    if tipo == "Jinete":                                       # el caballo se ve de perfil (3/4)
        m = caballo(etnia)
        jinete = soldado(etnia, piernas=False).unir(arma(etnia))
        m.unir(jinete.mover(-0.03, 0, 0.18))
        for y0 in (0.09, -0.13):
            m.caja(-0.05, y0, 0.2, 0.02, y0 + 0.04, 0.37, P.oscurecer(P.COLOR_ETNIA[etnia], 0.3))
        return m.girar("z", -30).escalar(1.45)
    elif tipo == "Campeón":
        m = soldado(etnia, elite=True).unir(arma(etnia)).unir(estandarte(etnia)).escalar(1.12)
    elif tipo == "Escudero":
        m = soldado(etnia).unir(arma(etnia)).unir(escudo(etnia))
    else:
        m = soldado(etnia).unir(arma(etnia))
    return m.girar("z", 25).escalar(1.6)


# ================================================================== aldeas
def plaza(m, color=None):
    m.prisma(0, 0, 0, 0.44, 0.42, 0.025, 8, color or P.aclarar(P.TIERRA, 0.25), giro=22.5)


def villa_romana(m, x, y, color):
    m.caja(x - 0.13, y - 0.1, 0.02, x + 0.13, y + 0.1, 0.15, (238, 228, 204))
    m.tejado(x - 0.15, y - 0.12, x + 0.15, y + 0.12, 0.15, 0.08, color)
    m.caja(x + 0.13, y - 0.025, 0.02, x + 0.136, y + 0.025, 0.1, OSCURO)
    m.caja(x - 0.06, y + 0.1, 0.07, x - 0.02, y + 0.106, 0.11, OSCURO)
    return (x, y, 0.24)


def aldea_romanos(m, nivel, c):
    if nivel == 1:
        return villa_romana(m, 0.03, -0.03, c)
    if nivel == 2:
        villa_romana(m, -0.13, 0.12, c)
        return villa_romana(m, 0.13, -0.13, c)
    m.caja(-0.27, -0.2, 0.02, 0.27, 0.2, 0.08, (206, 198, 186))                  # templo
    m.caja(0.27, -0.13, 0.02, 0.33, 0.13, 0.05, (206, 198, 186))
    m.caja(-0.18, -0.11, 0.08, 0.12, 0.11, 0.28, (238, 228, 204))
    for x in (-0.22, -0.1, 0.02, 0.14):
        for y in (-0.16, 0.16):
            m.prisma(x, y, 0.08, 0.022, 0.022, 0.2, 6, LANA)
    for y in (-0.08, 0.0, 0.08):
        m.prisma(0.22, y, 0.08, 0.022, 0.022, 0.2, 6, LANA)
    m.caja(-0.26, -0.19, 0.28, 0.26, 0.19, 0.31, LANA)
    m.tejado(-0.27, -0.2, 0.27, 0.2, 0.31, 0.11, c)
    m.caja(0.265, -0.03, 0.33, 0.275, 0.03, 0.37, ORO)
    return (0.0, 0.0, 0.42)


def casa_vikinga(m, x, y, largo, ancho, color_paja, c):
    m.caja(x - largo / 2, y - ancho / 2, 0.02, x + largo / 2, y + ancho / 2, 0.13, (148, 100, 64))
    m.tejado(x - largo / 2 - 0.02, y - ancho / 2 - 0.03, x + largo / 2 + 0.02, y + ancho / 2 + 0.03, 0.13, 0.17, color_paja)
    m.caja(x + largo / 2, y - 0.025, 0.02, x + largo / 2 + 0.006, y + 0.025, 0.1, OSCURO)
    for lado in (-1, 1):                                       # cabezas de dragón en la cumbrera
        m.prisma(x + lado * (largo / 2 + 0.03), y, 0.27, 0.02, 0, 0.08, 4, MADERA)
    for i in range(3):
        m.prisma(x - largo / 3 + i * largo / 3, y + ancho / 2 + 0.004, 0.08, 0.03, 0.03, 0.006, 8, c if i % 2 else LANA)
    return (x, y, 0.32)


def aldea_vikingos(m, nivel, c):
    paja = (104, 112, 64)
    if nivel == 1:
        return casa_vikinga(m, 0.0, 0.0, 0.34, 0.2, paja, c)
    if nivel == 2:
        casa_vikinga(m, 0.06, -0.1, 0.32, 0.18, paja, c)
        m.caja(-0.24, 0.08, 0.02, -0.08, 0.22, 0.11, (148, 100, 64))
        m.piramide(-0.26, 0.06, -0.06, 0.24, 0.11, 0.1, paja)
        return (0.06, -0.1, 0.3)
    casa_vikinga(m, 0.04, 0.05, 0.46, 0.24, paja, c)
    m.caja(-0.27, -0.27, 0.02, -0.17, -0.17, 0.36, (148, 100, 64))                 # torre de vigía
    m.piramide(-0.29, -0.29, -0.15, -0.15, 0.36, 0.12, paja)
    return (-0.22, -0.22, 0.5)


def casa_adobe(m, x, y, w, alto):
    arena = (228, 196, 134)
    m.caja(x - w / 2, y - w / 2, 0.02, x + w / 2, y + w / 2, alto, arena)
    m.caja(x - w / 2, y - w / 2, alto, x + w / 2, y + w / 2, alto + 0.02, P.aclarar(arena, 0.2))
    m.caja(x + w / 2, y - 0.025, 0.02, x + w / 2 + 0.006, y + 0.025, 0.1, OSCURO)
    m.caja(x - 0.03, y + w / 2, alto - 0.07, x + 0.03, y + w / 2 + 0.006, alto - 0.03, AZUL_LAPIS)
    return (x, y, alto + 0.08)


def palmera(m, x, y):
    for i in range(4):
        m.prisma(x + i * 0.012, y, 0.02 + i * 0.07, 0.022, 0.02, 0.075, 5, MADERA)
    for k in range(6):
        hoja = Malla().caja(0, -0.022, -0.006, 0.17, 0.022, 0.006, (70, 150, 70)).girar("y", 25).girar("z", k * 60 + 10)
        m.unir(hoja.mover(x + 0.05, y, 0.31))


def aldea_egipcios(m, nivel, c):
    if nivel == 3:
        m.piramide(-0.27, -0.27, 0.23, 0.23, 0.02, 0.5, (228, 196, 134))
        m.piramide(-0.065, -0.065, 0.025, 0.025, 0.42, 0.1, ORO)
        m.caja(0.2, 0.18, 0.02, 0.26, 0.24, 0.32, (228, 196, 134))
        m.piramide(0.2, 0.18, 0.26, 0.24, 0.32, 0.06, ORO)
        palmera(m, -0.2, 0.25)
        return (-0.02, -0.02, 0.58)
    tope = casa_adobe(m, -0.04, -0.02, 0.24, 0.16) if nivel == 1 else casa_adobe(m, 0.12, -0.12, 0.22, 0.2)
    if nivel == 2:
        casa_adobe(m, -0.16, 0.1, 0.2, 0.13)
    palmera(m, 0.2, 0.2)
    return tope


def casa_japonesa(m, x, y, w, c):
    m.caja(x - w / 2, y - w / 2 * 0.8, 0.02, x + w / 2, y + w / 2 * 0.8, 0.13, (240, 234, 222))
    for dx in (-1, 1):
        for dy in (-1, 1):
            m.caja(x + dx * w / 2 - 0.012, y + dy * w * 0.4 - 0.012, 0.02, x + dx * w / 2 + 0.012, y + dy * w * 0.4 + 0.012, 0.13, MADERA)
    m.caja(x + w / 2, y - 0.03, 0.02, x + w / 2 + 0.006, y + 0.03, 0.1, MADERA)
    m.prisma(x, y, 0.13, w * 0.82, w * 0.25, 0.1, 4, P.oscurecer(c, 0.35), giro=45)
    return (x, y, 0.26)


def aldea_samurais(m, nivel, c):
    if nivel == 1:
        return casa_japonesa(m, 0.02, -0.02, 0.28, c)
    if nivel == 2:
        casa_japonesa(m, 0.1, -0.12, 0.26, c)
        for y in (0.06, 0.26):                                  # puerta torii
            m.prisma(-0.2, y, 0.02, 0.016, 0.016, 0.22, 6, c)
        m.caja(-0.22, 0.02, 0.22, -0.18, 0.3, 0.245, c)
        m.caja(-0.215, 0.04, 0.18, -0.185, 0.28, 0.195, c)
        return (0.1, -0.12, 0.25)
    z = 0.02                                                     # pagoda de tres pisos
    for i, w in enumerate((0.26, 0.2, 0.15)):
        m.caja(-w / 2, -w / 2, z, w / 2, w / 2, z + 0.1, (240, 234, 222))
        m.prisma(0, 0, z + 0.1, w * 0.95 + 0.05, w * 0.3, 0.06, 4, P.oscurecer(c, 0.35), giro=45)
        z += 0.16
    m.prisma(0, 0, z - 0.06, 0.015, 0.008, 0.16, 6, ORO)
    return (0.0, 0.0, z + 0.12)


def aldea_neutral(m, nivel):
    sitios = [(0.03, -0.02)] if nivel == 1 else [(0.1, -0.12), (-0.14, 0.1), (0.14, 0.16)][:nivel]
    for x, y in sitios:
        m.prisma(x, y, 0.02, 0.1, 0.1, 0.09, 7, (190, 170, 146))
        m.prisma(x, y, 0.11, 0.13, 0, 0.12, 7, P.PAJA)
        m.caja(x + 0.09, y - 0.022, 0.02, x + 0.102, y + 0.022, 0.08, OSCURO)


def aldea(etnia, nivel, tamaño=1.3):
    """Plaza de tierra + edificios de cada civilización (un poco más grandes que la escala real)."""
    edificios = Malla()
    if etnia is None:
        aldea_neutral(edificios, nivel)
        bandera = None
    else:
        funcion = {"Romanos": aldea_romanos, "Vikingos": aldea_vikingos, "Egipcios": aldea_egipcios, "Samuráis": aldea_samurais}[etnia]
        bandera = funcion(edificios, nivel, P.COLOR_ETNIA[etnia])
        bandera = tuple(v * tamaño for v in bandera)
    m = Malla()
    plaza(m)
    return m.unir(edificios.escalar(tamaño)), bandera


# ================================================================== texturas de efectos (2D)
def textura(w, h, alfa, color=(255, 255, 255), escala=1):
    """Crea una imagen calculando la transparencia de cada píxel con la función alfa(u, v), u y v en [-1, 1]."""
    pequena = pygame.Surface((w // escala, h // escala), pygame.SRCALPHA)
    for x in range(pequena.get_width()):
        for y in range(pequena.get_height()):
            u = (x + 0.5) / pequena.get_width() * 2 - 1
            v = (y + 0.5) / pequena.get_height() * 2 - 1
            a = max(0.0, min(1.0, alfa(u, v)))
            pequena.set_at((x, y), color + (int(a * 255),))
    return pygame.transform.smoothscale(pequena, (w, h)) if escala > 1 else pequena


def efectos():
    guardar(textura(64, 64, lambda u, v: max(0, 1 - math.hypot(u, v)) ** 1.6), (32, 32), "efectos/brillo")
    guardar(textura(48, 48, lambda u, v: max(0, 1 - math.hypot(u, v)) ** 0.8), (24, 24), "efectos/humo")
    guardar(textura(120, 60, lambda u, v: math.exp(-((math.hypot(u, v) - 0.78) / 0.12) ** 2)), (60, 30), "efectos/anillo")
    guardar(textura(96, 48, lambda u, v: 0.25 + 0.75 * max(0, (abs(u) + abs(v)) - 0.55) / 0.45
                    if abs(u) + abs(v) <= 1 else 0), (48, 24), "efectos/resalte")
    guardar(textura(60, 260, lambda u, v: math.exp(-(u / 0.45) ** 2) * max(0, 1 - abs(v)) ** 0.6), (30, 260), "efectos/rayo")
    guardar(textura(1280, 720, lambda u, v: max(0, (math.hypot(u * 0.9, v) - 0.55)) ** 1.6 * 1.3,
                    color=(14, 10, 30), escala=8), (0, 0), "efectos/vineta")


# ================================================================== iconos (2D facetados)
def icono_2d(tam, poligonos):
    """poligonos: lista de (color, [(x, y), ...]) en coordenadas de 0 a 1."""
    grande = pygame.Surface((tam * SUPER, tam * SUPER), pygame.SRCALPHA)
    for color, pts in poligonos:
        pygame.draw.polygon(grande, color, [(x * tam * SUPER, y * tam * SUPER) for x, y in pts])
    return reducir(grande, tam, tam)


def iconos():
    rojo = (226, 72, 72)
    guardar(icono_2d(22, [
        (P.CONTORNO, [(0.5, 0.95), (0.04, 0.45), (0.04, 0.22), (0.24, 0.06), (0.5, 0.22), (0.76, 0.06), (0.96, 0.22), (0.96, 0.45)]),
        (rojo, [(0.5, 0.86), (0.12, 0.44), (0.12, 0.26), (0.26, 0.14), (0.5, 0.3)]),
        (P.oscurecer(rojo, 0.3), [(0.5, 0.86), (0.88, 0.44), (0.88, 0.26), (0.74, 0.14), (0.5, 0.3)]),
        (P.aclarar(rojo, 0.4), [(0.18, 0.28), (0.26, 0.2), (0.34, 0.26), (0.22, 0.36)])]), (11, 11), "iconos/corazon")
    guardar(icono_2d(22, [
        (P.CONTORNO, [(0.92, 0.04), (0.98, 0.1), (0.42, 0.66), (0.34, 0.58)]),
        (METAL, [(0.9, 0.08), (0.92, 0.1), (0.4, 0.62), (0.38, 0.6)]),
        (P.aclarar(METAL, 0.4), [(0.88, 0.06), (0.94, 0.06), (0.94, 0.12), (0.4, 0.6)]),
        (ORO, [(0.2, 0.5), (0.28, 0.42), (0.58, 0.72), (0.5, 0.8)]),
        (MADERA, [(0.32, 0.64), (0.38, 0.7), (0.14, 0.94), (0.06, 0.86)])]), (11, 11), "iconos/espada")
    guardar(icono_2d(22, [
        (P.CONTORNO, [(0.08, 0.08), (0.92, 0.08), (0.92, 0.5), (0.5, 0.96), (0.08, 0.5)]),
        ((120, 150, 190), [(0.16, 0.16), (0.5, 0.16), (0.5, 0.86), (0.16, 0.5)]),
        ((84, 108, 150), [(0.5, 0.16), (0.84, 0.16), (0.84, 0.5), (0.5, 0.86)]),
        (P.aclarar(METAL, 0.3), [(0.46, 0.24), (0.54, 0.24), (0.54, 0.7), (0.46, 0.7)])]), (11, 11), "iconos/escudo")
    guardar(icono_2d(22, [
        (P.CONTORNO, [(0.1, 0.3), (0.55, 0.3), (0.55, 0.1), (0.95, 0.5), (0.55, 0.9), (0.55, 0.7), (0.1, 0.7)]),
        ((130, 210, 120), [(0.18, 0.38), (0.62, 0.38), (0.62, 0.26), (0.85, 0.5), (0.18, 0.5)]),
        ((84, 160, 90), [(0.18, 0.5), (0.85, 0.5), (0.62, 0.74), (0.62, 0.62), (0.18, 0.62)])]), (11, 11), "iconos/mover")
    trufa = Malla().esfera(0, 0, 0, 0.16, (110, 74, 58), lados=7, anillos=5)
    imagen, ancla = renderizar(trufa, variacion=10)
    guardar(imagen, ancla, "iconos/trufa")
    casa = Malla()
    casa.caja(-0.12, -0.1, 0, 0.12, 0.1, 0.13, (238, 228, 204)).tejado(-0.14, -0.12, 0.14, 0.12, 0.13, 0.1, (214, 92, 70))
    imagen, ancla = renderizar(casa)
    guardar(imagen, ancla, "iconos/casa")
    guardar(icono_2d(26, [
        (P.CONTORNO, [(0.12, 0.04), (0.12, 0.92), (0.34, 0.72), (0.5, 0.98), (0.64, 0.92), (0.5, 0.66), (0.8, 0.64)]),
        ((248, 240, 222), [(0.18, 0.14), (0.18, 0.78), (0.35, 0.62), (0.5, 0.88), (0.56, 0.86), (0.42, 0.58), (0.66, 0.58)]),
        ((206, 194, 176), [(0.18, 0.14), (0.66, 0.58), (0.42, 0.58)])]), (3, 3), "iconos/cursor")
    for etnia, c in P.COLOR_ETNIA.items():
        escudo_base = [
            (P.CONTORNO, [(0.08, 0.04), (0.92, 0.04), (0.92, 0.52), (0.5, 0.98), (0.08, 0.52)]),
            (P.aclarar(c, 0.15), [(0.15, 0.11), (0.5, 0.11), (0.5, 0.88), (0.15, 0.5)]),
            (P.oscurecer(c, 0.2), [(0.5, 0.11), (0.85, 0.11), (0.85, 0.5), (0.5, 0.88)])]
        simbolo = {
            "Romanos": [(ORO, [(0.3, 0.26), (0.7, 0.26), (0.7, 0.34), (0.54, 0.34), (0.54, 0.72), (0.46, 0.72), (0.46, 0.34), (0.3, 0.34)])],
            "Vikingos": [(LANA, [(0.5, 0.22), (0.66, 0.4), (0.5, 0.58), (0.34, 0.4)]),
                         (LANA, [(0.46, 0.5), (0.54, 0.5), (0.54, 0.76), (0.46, 0.76)])],
            "Egipcios": [(AZUL_LAPIS, [(0.46, 0.38), (0.54, 0.38), (0.54, 0.78), (0.46, 0.78)]),
                         (AZUL_LAPIS, [(0.32, 0.42), (0.68, 0.42), (0.68, 0.5), (0.32, 0.5)]),
                         (AZUL_LAPIS, [(0.5, 0.18), (0.6, 0.28), (0.5, 0.38), (0.4, 0.28)])],
            "Samuráis": [(LANA, [(0.5, 0.2), (0.64, 0.3), (0.7, 0.46), (0.64, 0.6), (0.5, 0.68), (0.36, 0.6), (0.3, 0.46), (0.36, 0.3)]),
                         (c, [(0.5, 0.34), (0.58, 0.46), (0.5, 0.56), (0.42, 0.46)])],
        }[etnia]
        guardar(icono_2d(22, escudo_base + simbolo), (11, 11), f"iconos/emblema_{slug(etnia)}")


# ================================================================== todo
def main():
    pygame.init()
    pygame.display.set_mode((1, 1))
    anclas.clear()
    for etnia in P.COLOR_ETNIA:
        for tipo in TIPOS:
            imagen, ancla = renderizar(unidad(etnia, tipo), variacion=3, semilla=len(tipo))
            guardar(imagen, ancla, f"tropas/{slug(etnia)}_{slug(tipo)}")
    for etnia in list(P.COLOR_ETNIA) + [None]:
        for nivel in (1, 2, 3):
            malla, bandera = aldea(etnia, nivel)
            imagen, ancla = renderizar(malla, variacion=4, semilla=nivel)
            extra = {}
            if bandera:
                bx, by = proyectar(bandera)
                extra["bandera"] = [round(ancla[0] + bx), round(ancla[1] + by)]
            guardar(imagen, ancla, f"aldeas/{slug(etnia) if etnia else 'neutral'}_{nivel}", extra)
    colores_cima = {"llanura": P.HIERBA, "bosque": P.mezclar(P.HIERBA, P.BOSQUE, 0.45), "montaña": P.mezclar(P.HIERBA, P.ROCA, 0.55)}
    for tipo, color in colores_cima.items():
        for variante in (1, 2, 3):
            tono = P.mezclar(color, (150, 190, 80) if tipo == "llanura" else color, 0.12 * (variante - 1))
            imagen, ancla = renderizar(losa(tono, semilla=variante * 7 + len(tipo)), variacion=5, semilla=variante)
            guardar(imagen, ancla, f"casillas/{slug(tipo).replace('ñ', 'n')}_{variante}")
    for i in range(1, 5):
        guardar(*renderizar(pino(i), variacion=6, semilla=i), f"decorado/pino_{i}")
    for i in range(1, 4):
        guardar(*renderizar(arbol(i), variacion=6, semilla=i), f"decorado/arbol_{i}")
        guardar(*renderizar(roca(i), variacion=8, semilla=i), f"decorado/roca_{i}")
        guardar(*renderizar(nube(i), variacion=2, semilla=i), f"decorado/nube_{i}")
    guardar(*renderizar(monte(1, False), variacion=7), "decorado/monte_1")
    guardar(*renderizar(monte(2, True), variacion=7), "decorado/monte_2")
    efectos()
    iconos()
    with open(os.path.join(SALIDA, "sprites.json"), "w", encoding="utf-8") as f:
        json.dump(anclas, f, indent=1, ensure_ascii=False, sort_keys=True)
    print(f"{len(anclas)} sprites generados en {SALIDA}")


if __name__ == "__main__":
    main()
