"""Paleta cerrada del juego. Todos los colores salen de aquí.

Reglas de arte: la luz viene de arriba a la izquierda (cara izquierda clara,
cara derecha oscura). Las sombras tiran a violeta (frío) y las luces a crema
(cálido), así los colores no se ven 'planos'.
"""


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
    "Egipcios": (240, 182, 48),      # oro del desierto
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
