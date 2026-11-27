"""Efectos visuales: chispas que brillan, fragmentos low poly, humo, ondas, rayos de luz,
números flotantes, sacudida de pantalla y el pequeño parón al golpear."""
import math
import random

import pygame

from vista import paleta as P
from vista import sprites, texto

_escaladas = {}


def _escalada(imagen, w, h):
    """Copia redimensionada de una imagen (en caché por tamaño)."""
    clave = (id(imagen), w, h)
    if clave not in _escaladas:
        if len(_escaladas) > 600:
            _escaladas.clear()
        _escaladas[clave] = pygame.transform.smoothscale(imagen, (max(1, w), max(1, h)))
    return _escaladas[clave]


class Efectos:
    def __init__(self):
        self.particulas = []      # cada partícula es un diccionario con su "tipo"
        self.textos = []
        self.sacudida = 0.0
        self.congelado = 0.0

    # ---------- crear ----------
    def chispas(self, x, y, color, cuantas=12, fuerza=240, vida=0.55):
        for _ in range(cuantas):
            angulo, rapidez = random.uniform(0, math.tau), random.uniform(0.3, 1) * fuerza
            self.particulas.append(dict(tipo="chispa", x=x, y=y, vx=math.cos(angulo) * rapidez,
                                        vy=math.sin(angulo) * rapidez * 0.6 - 90, vida=vida * random.uniform(0.6, 1),
                                        total=vida, color=color, tam=random.uniform(3, 6), gravedad=520))

    def destellos(self, x, y, color, cuantas=10):
        for _ in range(cuantas):
            self.particulas.append(dict(tipo="chispa", x=x + random.uniform(-28, 28), y=y + random.uniform(-10, 10),
                                        vx=random.uniform(-10, 10), vy=-random.uniform(40, 110), vida=random.uniform(0.6, 1.1),
                                        total=1.1, color=color, tam=random.uniform(3, 5), gravedad=-30))

    def fragmentos(self, x, y, colores, cuantas=14):
        """Trozos triangulares que saltan y rebotan (al morir una tropa)."""
        for _ in range(cuantas):
            angulo, rapidez = random.uniform(math.pi * 1.05, math.pi * 1.95), random.uniform(120, 300)
            self.particulas.append(dict(tipo="fragmento", x=x, y=y, vx=math.cos(angulo) * rapidez, vy=math.sin(angulo) * rapidez,
                                        vida=random.uniform(0.8, 1.3), total=1.3, color=random.choice(colores),
                                        tam=random.uniform(5, 10), giro=random.uniform(0, 6), vgiro=random.uniform(-12, 12),
                                        suelo=y + random.uniform(18, 30), gravedad=900))

    def humo(self, x, y, cuantas=5, color=(244, 238, 226)):
        for _ in range(cuantas):
            self.particulas.append(dict(tipo="humo", x=x + random.uniform(-14, 14), y=y + random.uniform(-4, 4),
                                        vx=random.uniform(-25, 25), vy=-random.uniform(10, 35), vida=random.uniform(0.45, 0.8),
                                        total=0.8, color=color, tam=random.uniform(14, 22), gravedad=0))

    def anillo(self, x, y, color, tam=1.0):
        self.particulas.append(dict(tipo="anillo", x=x, y=y, vx=0, vy=0, vida=0.7, total=0.7, color=color, tam=tam, gravedad=0))

    def rayo(self, x, y, color):
        self.particulas.append(dict(tipo="rayo", x=x, y=y, vx=0, vy=0, vida=1.0, total=1.0, color=color, tam=1, gravedad=0))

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
            if p["tipo"] == "fragmento":
                p["giro"] += p["vgiro"] * dt
                if p["y"] > p["suelo"] and p["vy"] > 0:          # rebote
                    p["y"], p["vy"], p["vx"] = p["suelo"], -p["vy"] * 0.35, p["vx"] * 0.6
            elif p["tipo"] == "humo":
                p["tam"] += 40 * dt
        self.particulas = [p for p in self.particulas if p["vida"] > 0]
        for t in self.textos:
            t[4] += dt
            t[1] -= 38 * dt * max(0.2, 1 - t[4])
        self.textos = [t for t in self.textos if t[4] < 1.2]
        self.sacudida = max(0.0, self.sacudida - dt * 30)

    def desplazamiento(self):
        if self.sacudida <= 0:
            return 0, 0
        return random.uniform(-1, 1) * self.sacudida, random.uniform(-1, 1) * self.sacudida

    # ---------- dibujar ----------
    def dibujar_particulas(self, sup):
        for p in self.particulas:
            vida = p["vida"] / p["total"]
            if p["tipo"] == "chispa":
                lado = int(p["tam"] * 6)
                brillo = _escalada(sprites.tintado("efectos/brillo", p["color"], aditivo=True), lado, lado)
                sup.blit(brillo, (p["x"] - lado // 2, p["y"] - lado // 2), special_flags=pygame.BLEND_RGB_ADD)
                pygame.draw.circle(sup, P.aclarar(p["color"], 0.6), (p["x"], p["y"]), max(1, p["tam"] * vida * 0.6))
            elif p["tipo"] == "fragmento":
                puntos = [(p["x"] + math.cos(p["giro"] + k * 2.1) * p["tam"], p["y"] + math.sin(p["giro"] + k * 2.1) * p["tam"] * 0.8)
                          for k in range(3)]
                color = p["color"] if math.sin(p["giro"]) > 0 else P.oscurecer(p["color"], 0.3)
                pygame.draw.polygon(sup, color, puntos)
            elif p["tipo"] == "humo":
                lado = int(p["tam"]) // 4 * 4 + 4
                nube = _escalada(sprites.tintado("efectos/humo", p["color"]), lado, lado)
                nube.set_alpha(int(170 * vida))
                sup.blit(nube, (p["x"] - lado // 2, p["y"] - lado // 2))
            elif p["tipo"] == "anillo":
                crecer = 0.3 + (1 - vida) * 1.5 * p["tam"]
                onda = _escalada(sprites.tintado("efectos/anillo", p["color"]), int(120 * crecer) // 4 * 4, int(60 * crecer) // 4 * 4)
                onda.set_alpha(int(255 * vida))
                sup.blit(onda, (p["x"] - onda.get_width() // 2, p["y"] - onda.get_height() // 2))
            elif p["tipo"] == "rayo":
                ancho = int(60 * (0.4 + vida)) // 4 * 4
                luz = _escalada(sprites.tintado("efectos/rayo", p["color"], aditivo=True), ancho, 260)
                luz.set_alpha(int(255 * min(1, vida * 1.6)))
                sup.blit(luz, (p["x"] - ancho // 2, p["y"] - 250), special_flags=pygame.BLEND_RGB_ADD)

    def dibujar_textos(self, sup):
        for x, y, mensaje, color, edad in self.textos:
            imagen = texto.render(mensaje, texto.NUMERO, color)
            # "pop": aparece pequeño, se pasa de tamaño y vuelve a su sitio
            escala = 1.0 + 0.6 * math.sin(min(1, edad / 0.25) * math.pi) * (1 - min(1, edad / 0.25) * 0.5)
            if edad < 0.25:
                imagen = pygame.transform.smoothscale(imagen, (int(imagen.get_width() * escala), int(imagen.get_height() * escala)))
            if edad > 0.85:
                imagen = imagen.copy()
                imagen.set_alpha(int(255 * (1.2 - edad) / 0.35))
            sup.blit(imagen, (x - imagen.get_width() // 2, y - imagen.get_height() // 2))
