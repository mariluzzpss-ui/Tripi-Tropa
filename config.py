"""Constantes del juego. Todo lo que se quiera 'tocar' o equilibrar está aquí."""

# --- Pantalla ---
ANCHO, ALTO = 1280, 720
FPS = 60

# --- Reglas del juego ---
TAMAÑO_MAPA = 12          # el tablero es de 12 x 12 casillas
MAX_RONDAS = 25           # si nadie gana antes, gana quien tenga más puntos
TRUFAS_INICIALES = 5
NIVEL_MAXIMO = 3          # nivel máximo de un asentamiento
COSTE_MEJORA = 4          # mejorar cuesta 4 x nivel actual
ALDEAS_LIBRES = 6         # asentamientos neutrales repartidos por el mapa
BONO_BOSQUE = 1           # +1 de defensa para quien está en un bosque

# Tipos de casilla por los que se puede caminar
CAMINABLES = ("llanura", "bosque")

# Las cuatro etnias (civilizaciones)
ETNIAS = ["Romanos", "Vikingos", "Egipcios", "Samuráis"]

# Tipos de tropa. "nivel" = nivel mínimo del asentamiento para entrenarla.
TROPAS = {
    "Guerrero": {"vida": 10, "daño": 4, "defensa": 1, "movimiento": 1, "coste": 2, "nivel": 1},
    "Jinete":   {"vida": 8,  "daño": 4, "defensa": 0, "movimiento": 2, "coste": 3, "nivel": 1},
    "Escudero": {"vida": 14, "daño": 3, "defensa": 2, "movimiento": 1, "coste": 3, "nivel": 2},
    "Campeón":  {"vida": 22, "daño": 6, "defensa": 2, "movimiento": 1, "coste": 7, "nivel": 3},
}
