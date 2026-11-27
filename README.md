# Tripi Tropa

Juego de estrategia por turnos inspirado en *Polytopia*, hecho con Python y pygame.
Cuatro civilizaciones (Romanos, Vikingos, Egipcios y Samuráis) se disputan una isla:
capturan aldeas, entrenan tropas con trufas, forman alianzas... y se traicionan.

## Puesta en marcha

```bash
python3 -m venv .venv
source .venv/bin/activate          # en Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## Cómo se juega

| Acción | Cómo |
| --- | --- |
| Elegir una tropa o aldea | Clic izquierdo |
| Moverse | Clic en una casilla blanca |
| Atacar | Clic en una casilla roja (enemigo pegado a tu tropa) |
| Entrenar / mejorar | Elige tu aldea y usa el panel de la derecha |
| Proponer o romper una alianza | Botones del marcador (arriba a la izquierda) |
| Terminar el turno | Botón *Terminar turno* o ENTER |
| Cancelar selección | Clic derecho o ESC |
| Acelerar a los bots | Mantener ESPACIO |
| Silenciar | M |

Reglas principales:

- Cada tropa hace **una** cosa por turno: moverse o atacar. Si el enemigo sobrevive, contraataca.
- Pisar una aldea ajena (o neutral) la captura. Cada aldea produce `nivel + 1` trufas por turno.
- Mejorar una aldea desbloquea tropas mejores (Escudero en nivel 2, Campeón en nivel 3).
- Un pueblo sin aldeas queda eliminado. Si al final solo quedan pueblos aliados, la alianza se rompe: **solo puede quedar uno**.
- Si nadie gana antes de la ronda 25, gana quien tenga más puntos.

## Estructura del código

El código separa la **lógica** (no sabe nada de pygame) de la **vista** (dibujo y ratón):

```
main.py                bucle principal: eventos -> actualizar -> dibujar
config.py              todas las constantes y reglas (fácil de equilibrar)
eventos.py             el modelo "avisa" de lo que pasa y la vista lo anima
modelo/                una clase por archivo, igual que el diagrama UML
  juego.py             Juego: turnos, victoria
  tablero.py           Tablero: genera el mapa, distancias y caminos
  casilla.py           Casilla
  etnia.py             Etnia: trufas, alianzas
  tropa.py             Tropa: moverse, atacar, morir
  asentamiento.py      Asentamiento: producir, mejorar, capturar, entrenar
  jugador.py           Jugador (clase abstracta)
  jugador_humano.py    JugadorHumano
  jugador_bot.py       JugadorBot (la inteligencia artificial)
vista/                 todo lo que se ve
  menu.py, partida.py  las dos pantallas
  mundo.py             dibuja la isla y anima las tropas
  hud.py, ui.py        interfaz (paneles, botones)
  oceano.py            mar animado, costa y nubes
  efectos.py           partículas, números flotantes, sacudidas
  sprites.py           carga los PNG de assets/sprites
herramientas/
  generar_sprites.py   crea todos los sprites (no se usa al jugar)
assets/                sprites PNG y fuentes
```

### Bots en una sola acción por llamada

`Jugador.jugar_turno()` se llama una y otra vez durante el turno y devuelve `True` cuando el
turno ha terminado. El bot hace **una** acción por llamada; así la vista puede animar cada
movimiento antes de que llegue el siguiente. El humano devuelve `True` cuando pulsa *Terminar turno*.

## Los sprites

Todos los dibujos son imágenes PNG en `assets/sprites/`. Los crea `herramientas/generar_sprites.py`,
un pequeño motor 3D *low poly*:

1. Cada objeto se modela con figuras sencillas (cajas, prismas, conos, esferas facetadas).
2. Se proyecta en isométrico, la misma perspectiva del tablero.
3. Cada cara se pinta de **un solo color** según la luz que recibe (sombreado plano), y eso da el aspecto low poly.
4. Se dibuja a 4x y se reduce, para que los bordes salgan suaves.

El archivo `sprites.json` guarda el punto de apoyo de cada imagen (los pies de una tropa, el
centro de una casilla...). Para regenerarlos:

```bash
python herramientas/generar_sprites.py
```

Los PNG se pueden retocar a mano (Aseprite, Piskel, Photoshop...): el juego usará la versión editada.

## Decisiones de arte (para que no parezca "hecho por IA")

Lo que delata un trabajo generado por IA suele ser lo genérico: degradados morados, brillos por
todas partes, emojis como iconos, fuentes por defecto y estilos que cambian de un dibujo a otro.
Para evitarlo:

- **Un único estilo para todo**: una misma luz (arriba a la izquierda), una misma proyección y el mismo sombreado plano en tropas, edificios, casillas e iconos.
- **Paleta cerrada** (`vista/paleta.py`): las sombras tiran a frío (violeta) y las luces a cálido (crema), en lugar de solo oscurecer o aclarar.
- **Identidad propia**: cada civilización tiene casco, arma, escudo y edificios reconocibles (penacho romano, cuernos vikingos, nemes y pirámide egipcios, kabuto y pagoda samuráis).
- **Interfaz facetada** a juego con el low poly, con fuentes con carácter (Lilita One y Kanit) e iconos dibujados para el juego.
- **Sensación al jugar** ("juice"): sacudida breve de pantalla, parón de impacto al golpear, números que rebotan, fragmentos al morir, ondas al capturar, rayo de luz al mejorar y saltos con aplastamiento al aterrizar.

Fuentes consultadas: [UX Collective: how to de-slopify your designs](https://uxdesign.cc/how-to-de-slopify-your-designs-4c40c57c1dc9),
[Seeles: how to avoid AI slop in game art](https://www.seeles.ai/resources/blogs/how-to-avoid-ai-slop-in-game-art),
[Unity: pixel art glossary](https://unity.com/glossary/pixel-art),
[Game feel in pygame](https://slicker.me/python/game_feel_pygame.htm).

## Créditos

- Fuentes [Lilita One](https://fonts.google.com/specimen/Lilita+One) y [Kanit](https://fonts.google.com/specimen/Kanit), licencia SIL Open Font License (ver `assets/fonts`).
- Sonidos sintetizados en código (`vista/sonido.py`).
