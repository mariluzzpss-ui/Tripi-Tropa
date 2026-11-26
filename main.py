import sys

import pygame

# --- Configuración ---
WIDTH, HEIGHT = 800, 600
FPS = 60
TITLE = "Tripi Tropa"

BG_COLOR = (20, 24, 38)
PLAYER_COLOR = (240, 200, 60)
PLAYER_SIZE = 40
PLAYER_SPEED = 300  # píxeles por segundo


def handle_events():
    """Procesa eventos. Devuelve False si hay que cerrar el juego."""
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            return False
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return False
    return True


def update(pos, dt):
    """Actualiza la lógica del juego. pos es la esquina superior izquierda del
    jugador (Vector2, en floats para un movimiento suave); dt está en segundos."""
    keys = pygame.key.get_pressed()
    direction = pygame.Vector2(
        (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - (keys[pygame.K_LEFT] or keys[pygame.K_a]),
        (keys[pygame.K_DOWN] or keys[pygame.K_s]) - (keys[pygame.K_UP] or keys[pygame.K_w]),
    )
    if direction.length_squared() > 0:
        direction = direction.normalize()  # misma velocidad en diagonal

    pos += direction * PLAYER_SPEED * dt
    # no salir de la pantalla
    pos.x = max(0, min(pos.x, WIDTH - PLAYER_SIZE))
    pos.y = max(0, min(pos.y, HEIGHT - PLAYER_SIZE))


def draw(screen, pos):
    screen.fill(BG_COLOR)
    player_rect = pygame.Rect(pos.x, pos.y, PLAYER_SIZE, PLAYER_SIZE)
    pygame.draw.rect(screen, PLAYER_COLOR, player_rect, border_radius=6)
    pygame.display.flip()


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption(TITLE)
    clock = pygame.time.Clock()

    player_pos = pygame.Vector2((WIDTH - PLAYER_SIZE) / 2, (HEIGHT - PLAYER_SIZE) / 2)

    running = True
    while running:
        dt = clock.tick(FPS) / 1000  # segundos desde el frame anterior
        running = handle_events()
        update(player_pos, dt)
        draw(screen, player_pos)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
