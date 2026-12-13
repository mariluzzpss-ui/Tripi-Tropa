"""Constantes del juego. Todo lo que se quiera 'tocar' o equilibrar está aquí."""

# --- Pantalla ---
ANCHO, ALTO = 1280, 720
FPS = 60

# --- Mapa ---
# Tamaños de isla que se pueden elegir en el menú: (casillas por lado, rondas máximas).
# En mapas grandes la conquista tarda más, así que hay más rondas.
TAMAÑOS = {"PEQUEÑO": (12, 25), "NORMAL": (18, 35), "ENORME": (24, 45)}
TAMAÑO_INICIAL = "NORMAL"
PARTE_DE_MAR = 0.45       # el 45 % más bajo del relieve es mar
PARTE_DE_MONTAÑA = 0.10   # el 10 % más alto de la tierra son montañas
PARTE_DE_BOSQUE = 0.32    # el 32 % más húmedo de las llanuras son bosques
CASILLAS_POR_ALDEA = 13   # una aldea neutral por cada 13 casillas de tierra

# --- Reglas del juego ---
MONEDAS_INICIALES = 5
NIVEL_MAXIMO = 3          # nivel máximo de un asentamiento
COSTE_MEJORA = 4          # mejorar cuesta 4 x nivel actual
BONO_BOSQUE = 1           # +1 de defensa para quien está en un bosque

# Tipos de casilla por los que se puede caminar
CAMINABLES = ("llanura", "bosque")

# Las cuatro etnias y los dibujos (sprites) que usa cada una. Todas tienen las mismas reglas.
ETNIAS = {"Romanos": "romanos", "Vikingos": "vikingos", "Árabes": "arabes", "Samuráis": "samurais"}

# Tipos de tropa. "nivel" = nivel mínimo del asentamiento para entrenarla.
TROPAS = {
    "Guerrero": {"vida": 10, "daño": 4, "defensa": 1, "movimiento": 1, "coste": 2, "nivel": 1},
    "Jinete":   {"vida": 8,  "daño": 4, "defensa": 0, "movimiento": 2, "coste": 3, "nivel": 1},
    "Escudero": {"vida": 14, "daño": 3, "defensa": 2, "movimiento": 1, "coste": 3, "nivel": 2},
    "Campeón":  {"vida": 22, "daño": 6, "defensa": 2, "movimiento": 1, "coste": 7, "nivel": 3},
}

# --- Día y noche (solo visual) ---
RONDAS_POR_DIA = 4        # cada 4 rondas pasa un día entero: amanecer, día, atardecer y noche
