"""Recursos compartidos: colores, fuentes y textos, sprites, sonido y música, y piezas de interfaz."""
import json
import os

import pygame

from config import ETNIAS

# ==================== PALETA ====================
def mezclar(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


SOMBRA = (44, 30, 70)
LUZ = (255, 236, 170)


def oscurecer(color, t=0.3):
    return mezclar(color, SOMBRA, t)


def aclarar(color, t=0.3):
    return mezclar(color, LUZ, t)


# --- Mundo ---
CONTORNO = (38, 26, 40)
MAR_PROFUNDO = (22, 58, 92)
AGUA = (48, 128, 178)
AGUA_CLARA = (120, 206, 222)
HIERBA = (128, 180, 74)
TIERRA = (156, 104, 66)
BOSQUE = (46, 112, 82)
ROCA = (146, 142, 160)
NIEVE = (242, 246, 252)
MADERA = (150, 100, 62)
TALLO = (240, 226, 190)
MANCHA = (255, 248, 230)
METAL = (204, 212, 222)
ORO = (244, 196, 72)
PAJA = (214, 176, 104)
NEUTRAL = (170, 160, 150)        # color de las aldeas sin dueño

COLOR_ETNIA = {
    "Romanos": (206, 58, 54),        # rojo legión
    "Vikingos": (62, 112, 220),      # azul del norte
    "Árabes": (240, 182, 48),        # oro del desierto
    "Samuráis": (156, 84, 196),      # violeta
}

# --- Interfaz: paneles facetados azul noche ---
PANEL = (30, 34, 54)
PANEL_CLARO = (54, 60, 90)
PANEL_BORDE = (12, 14, 26)
CREMA = (246, 236, 214)
ORO_TEXTO = (255, 206, 84)
ROJO = (238, 92, 78)
VERDE = (126, 214, 112)
GRIS = (150, 150, 170)
BOTON = (72, 86, 128)
BOTON_VERDE = (64, 150, 90)
BOTON_ROJO = (180, 72, 64)
BOTON_ORO = (206, 150, 52)


# ==================== TEXTO ====================
RUTA_FUENTES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "fonts")

CUERPO = ("Kanit-Medium.ttf", 17)
PEQUENA = ("Kanit-Medium.ttf", 14)
ETIQUETA = ("LilitaOne-Regular.ttf", 19)
NUMERO = ("LilitaOne-Regular.ttf", 24)
BOTON_GRANDE = ("LilitaOne-Regular.ttf", 26)
TITULO = ("LilitaOne-Regular.ttf", 44)
LOGO = ("LilitaOne-Regular.ttf", 108)

_fuentes = {}
_cache = {}


def _fuente(definicion):
    if definicion not in _fuentes:
        _fuentes[definicion] = pygame.font.Font(os.path.join(RUTA_FUENTES, definicion[0]), definicion[1])
    return _fuentes[definicion]


def ancho(texto, fuente=CUERPO):
    return _fuente(fuente).size(texto)[0]


def alto(fuente=CUERPO):
    return _fuente(fuente).get_height()


def render(texto, fuente=CUERPO, color=CREMA, sombra=True):
    """Superficie con el texto (y una sombra suave debajo). Se guarda en caché."""
    clave = (texto, fuente, color, sombra)
    if clave not in _cache:
        if len(_cache) > 800:
            _cache.clear()
        f = _fuente(fuente)
        letras = f.render(texto, True, color)
        if not sombra:
            _cache[clave] = letras
        else:
            caida = max(2, fuente[1] // 12)
            sup = pygame.Surface((letras.get_width() + caida, letras.get_height() + caida), pygame.SRCALPHA)
            sombra_txt = f.render(texto, True, (10, 8, 24))
            sombra_txt.set_alpha(150)
            sup.blit(sombra_txt, (caida, caida))
            sup.blit(letras, (0, 0))
            _cache[clave] = sup
    return _cache[clave]


def escribir(sup, texto, x, y, color=CREMA, fuente=CUERPO, ancla="izq", sombra=True):
    """ancla: izq, centro o der. Devuelve el rectángulo ocupado."""
    imagen = render(texto, fuente, color, sombra)
    if ancla == "centro":
        x -= imagen.get_width() // 2
    elif ancla == "der":
        x -= imagen.get_width()
    return sup.blit(imagen, (round(x), round(y)))


# ==================== SPRITES ====================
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


def dibujar(sup, nombre, x, y, otra_imagen=None):
    """Dibuja el sprite con su ancla en el punto (x, y). otra_imagen: una versión
    retocada del mismo sprite (por ejemplo en gris) que se coloca igual."""
    ax, ay = ancla(nombre)
    sup.blit(otra_imagen or imagen(nombre), (round(x - ax), round(y - ay)))


def toca(nombre, x, y, punto):
    """¿El punto cae encima de un píxel visible del sprite dibujado en (x, y)?"""
    ax, ay = ancla(nombre)
    px, py = round(punto[0] - x + ax), round(punto[1] - y + ay)
    dibujo = imagen(nombre)
    return dibujo.get_rect().collidepoint(px, py) and dibujo.get_at((px, py)).a > 60


# ---------- nombres de cada tipo de sprite ----------
def nombre_tropa(tipo, etnia):
    return f"tropas/{ETNIAS[etnia]}_{slug(tipo)}"


def nombre_aldea(etnia, nivel):
    return f"aldeas/{ETNIAS[etnia] if etnia else 'neutral'}_{nivel}"


def nombre_emblema(etnia):
    return f"iconos/emblema_{ETNIAS[etnia]}"


def bandera(nombre):
    """Punto (relativo al ancla) donde va la bandera de una aldea, o None."""
    if "bandera" not in DATOS[nombre]:
        return None
    (bx, by), (ax, ay) = DATOS[nombre]["bandera"], DATOS[nombre]["ancla"]
    return bx - ax, by - ay


def tropa(tipo, etnia, estado="normal"):
    """Imagen de una tropa. estado: 'normal', 'agotada' (más oscura: ya no puede actuar)
    o 'flash' (silueta blanca al recibir un golpe)."""
    nombre = nombre_tropa(tipo, etnia)
    if estado == "normal":
        return imagen(nombre)
    clave = nombre + ":" + estado
    if clave not in _imagenes:
        if estado == "flash":
            _imagenes[clave] = pygame.mask.from_surface(imagen(nombre)).to_surface(setcolor=(255, 255, 255, 255),
                                                                                   unsetcolor=(0, 0, 0, 0))
        else:                                                    # más oscura, sin perder su color
            oscura = imagen(nombre).copy()
            oscura.fill((130, 130, 145), special_flags=pygame.BLEND_RGB_MULT)
            _imagenes[clave] = oscura
    return _imagenes[clave]


def tintado(nombre, color):
    """Copia de un sprite blanco teñida de un color."""
    clave = (nombre, color)
    if clave not in _imagenes:
        copia = imagen(nombre).copy()
        copia.fill(color + (255,), special_flags=pygame.BLEND_RGBA_MULT)
        _imagenes[clave] = copia
    return _imagenes[clave]


# ==================== SONIDO Y MÚSICA ====================
# La música y los efectos son grabaciones descargadas con licencia libre (autores en assets/CREDITOS.txt),
# guardadas como .ogg en assets/sonidos y assets/musica. Aquí solo se cargan y se reproducen.
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUTA_SONIDOS = os.path.join(RAIZ, "assets", "sonidos")
RUTA_MUSICA = os.path.join(RAIZ, "assets", "musica")
VOLUMEN_MUSICA = 0.6
CANAL_CALMA, CANAL_BATALLA, CANAL_FINAL = 0, 1, 2      # canales reservados (los efectos no los pisan)
_sonidos = {}
_capas = {}
_entrada = [1.0]             # sube de 0 a 1 al empezar la partida: la música entra poco a poco
activado = True


def iniciar_sonido():
    global activado
    try:
        pygame.mixer.set_num_channels(16)
        pygame.mixer.set_reserved(3)
        for archivo in sorted(os.listdir(RUTA_SONIDOS)):
            _sonidos[archivo[:-4]] = pygame.mixer.Sound(os.path.join(RUTA_SONIDOS, archivo))
    except pygame.error:
        activado = False


def reproducir(nombre):
    if activado and nombre in _sonidos:
        _sonidos[nombre].play()


def alternar_sonido():
    global activado
    activado = not activado
    if pygame.mixer.get_init():
        pygame.mixer.music.set_volume(VOLUMEN_MUSICA if activado else 0)


def musica_menu():
    """Tema del menú: se va leyendo del disco mientras suena y se repite sin fin."""
    if not pygame.mixer.get_init():
        return
    for canal in (CANAL_CALMA, CANAL_BATALLA):
        pygame.mixer.Channel(canal).fadeout(800)
    if not pygame.mixer.music.get_busy():
        pygame.mixer.music.load(os.path.join(RUTA_MUSICA, "menu.ogg"))
        pygame.mixer.music.set_volume(VOLUMEN_MUSICA if activado else 0)
        pygame.mixer.music.play(-1, fade_ms=1500)


def musica_partida():
    """Música ADAPTATIVA: suenan a la vez dos canciones, una tranquila y otra de batalla.
    tension() decide cuánto se oye cada una, así la música 'reacciona' a lo que pasa."""
    if not pygame.mixer.get_init():
        return
    pygame.mixer.music.fadeout(1200)
    if not _capas:
        for capa in ("calma", "batalla"):
            _capas[capa] = pygame.mixer.Sound(os.path.join(RUTA_MUSICA, f"partida_{capa}.ogg"))
    _entrada[0] = 0.0
    pygame.mixer.Channel(CANAL_CALMA).set_volume(0)
    pygame.mixer.Channel(CANAL_BATALLA).set_volume(0)
    pygame.mixer.Channel(CANAL_CALMA).play(_capas["calma"], loops=-1)
    pygame.mixer.Channel(CANAL_BATALLA).play(_capas["batalla"], loops=-1)


def tension(valor, dt):
    """valor: 0 = paz (solo la canción tranquila) ... 1 = batalla (solo la de batalla).
    Entre medias se mezclan: es un fundido cruzado."""
    if not pygame.mixer.get_init():
        return
    _entrada[0] = min(1.0, _entrada[0] + dt / 2.5)
    volumen = VOLUMEN_MUSICA * _entrada[0] if activado else 0
    pygame.mixer.Channel(CANAL_CALMA).set_volume(volumen * (1 - valor))
    pygame.mixer.Channel(CANAL_BATALLA).set_volume(volumen * valor)


def musica_final(victoria):
    """Se apaga el tema de la partida y suena una fanfarria (o un lamento)."""
    if not pygame.mixer.get_init():
        return
    for canal in (CANAL_CALMA, CANAL_BATALLA):
        pygame.mixer.Channel(canal).fadeout(700)
    if activado:
        pygame.mixer.Channel(CANAL_FINAL).play(_sonidos["victoria" if victoria else "derrota"])


# ==================== UI ====================
_paneles = {}


def lienzo(ancho, alto):
    """Superficie opaca, SIN canal de transparencia, donde se dibuja la escena.
    En Mac la ventana tiene canal de transparencia: si se dibuja directamente en ella,
    los bordes transparentes de los dibujos salen como cajas negras o blancas."""
    return pygame.Surface((ancho, alto), 0, 32, (0xFF0000, 0x00FF00, 0x0000FF, 0))


def _chaflan(x, y, w, h, corte):
    return [(x + corte, y), (x + w - corte, y), (x + w, y + corte), (x + w, y + h - corte),
            (x + w - corte, y + h), (x + corte, y + h), (x, y + h - corte), (x, y + corte)]


def _forma(w, h, color, corte, alfa):
    """Dibujo de un panel/botón (se guarda en caché por tamaño y color)."""
    clave = (w, h, color, corte, alfa)
    if clave not in _paneles:
        s = pygame.Surface((w + 6, h + 6), pygame.SRCALPHA)
        pygame.draw.polygon(s, (6, 6, 18, 90), _chaflan(3, 5, w, h, corte))                     # sombra
        pygame.draw.polygon(s, PANEL_BORDE + (alfa,), _chaflan(0, 0, w, h, corte))
        pygame.draw.polygon(s, color + (alfa,), _chaflan(2, 2, w - 4, h - 4, max(1, corte - 1)))
        franja = min(h // 2, 34)                                                               # faceta de arriba más clara
        arriba = [(2 + corte, 2), (w - 2 - corte, 2), (w - 2, 2 + corte), (w - 2, franja), (2, franja - 4), (2, 2 + corte)]
        pygame.draw.polygon(s, aclarar(color, 0.12) + (alfa,), arriba)
        pygame.draw.line(s, aclarar(color, 0.35) + (alfa,), (2 + corte, 2), (w - 2 - corte, 2), 2)
        _paneles[clave] = s
    return _paneles[clave]


def panel(sup, rect, color=PANEL, corte=12, alfa=255):
    x, y, w, h = pygame.Rect(rect)
    sup.blit(_forma(w, h, color, corte, alfa), (x, y))


def coste(sup, x_derecha, y_centro, cantidad, color=ORO_TEXTO):
    """Dibuja '(moneda) cantidad' alineado a la derecha."""
    numero = escribir(sup, str(cantidad), x_derecha, y_centro - 13, color, ETIQUETA, "der")
    dibujar(sup, "iconos/moneda", numero.x - 14, y_centro)


class Boton:
    def __init__(self, rect, etiqueta, accion, color=BOTON, habilitado=True, precio=None, nota=None, fuente=ETIQUETA):
        self.rect = pygame.Rect(rect)
        self.etiqueta = etiqueta
        self.accion = accion
        self.color = color
        self.habilitado = habilitado
        self.precio = precio
        self.nota = nota
        self.fuente = fuente

    def contiene(self, pos):
        return self.rect.collidepoint(pos)

    def pulsar(self):
        if self.habilitado and self.accion:
            self.accion()

    def dibujar(self, sup, raton):
        encima = self.habilitado and self.contiene(raton)
        apretado = encima and pygame.mouse.get_pressed()[0]
        color = self.color if self.habilitado else mezclar(self.color, (70, 70, 84), 0.7)
        if encima:
            color = aclarar(color, 0.18)
        r = self.rect.move(0, 2 if apretado else (-1 if encima else 0))
        panel(sup, r, color, corte=8, alfa=255)
        tinta = CREMA if self.habilitado else GRIS
        y = r.centery - alto(self.fuente) // 2
        if self.precio is None and self.nota is None:
            escribir(sup, self.etiqueta, r.centerx, y, tinta, self.fuente, "centro")
            return
        escribir(sup, self.etiqueta, r.x + 12, y, tinta, self.fuente)
        if self.nota:
            escribir(sup, self.nota, r.right - 10, y, ROJO, self.fuente, "der")
        else:
            coste(sup, r.right - 10, r.centery, self.precio, ORO_TEXTO if self.habilitado else GRIS)
