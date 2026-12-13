# Tripi Tropa

Juego de estrategia por turnos inspirado en *Polytopia*, hecho con Python y pygame.
Cuatro civilizaciones (Romanos, Vikingos, Árabes y Samuráis), con exactamente las mismas tropas y reglas,
se disputan una isla generada al azar: capturan aldeas, entrenan tropas con monedas, forman alianzas... y se traicionan.

## Puesta en marcha

```bash
python3 -m venv .venv
source .venv/bin/activate          # en Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## El menú

- **Clic en cada civilización** para decidir si la lleva una **persona** (JUGADOR 1, 2...) o un **bot**.
  Pueden jugar de 1 a 4 personas **en el mismo ordenador**: al acabar cada turno sale un cartel para pasarse el ratón.
  Con 0 personas los cuatro bots juegan solos (modo espectador).
- **Tamaño de la isla**: PEQUEÑO (12×12), NORMAL (18×18) o ENORME (24×24).
- **OTRA ISLA** genera otra. La isla del fondo del menú es justo la que se va a jugar.

## Cómo se juega

| Acción | Cómo |
| --- | --- |
| Elegir una tropa o aldea | Clic izquierdo (en el muñeco o en el edificio) |
| Moverse | Clic en una casilla blanca |
| Atacar | Clic en un enemigo marcado en rojo (el panel de abajo te dice qué pasará) |
| Entrenar / mejorar | Elige tu aldea y usa el panel de la derecha |
| Mover la cámara | Arrastrar el mapa, flechas / WASD, rueda del ratón o clic en el minimapa |
| Proponer o romper una alianza | Botones ALIAR / ROMPER del marcador (arriba a la izquierda) |
| Terminar el turno | Botón *Terminar turno* o ENTER |
| Cancelar selección | Clic derecho o ESC |
| Acelerar a los bots | Mantener ESPACIO |
| Silenciar | M |

Reglas principales:

- Cada turno, una tropa puede **moverse y después atacar**. Atacar acaba su turno. Si el enemigo sobrevive, contraataca.
- Daño = ataque − defensa del otro (mínimo 1). En un bosque se defiende 1 más.
- Pisar una aldea ajena (o neutral) la captura. Cada aldea produce `nivel + 1` monedas por turno.
- Mejorar una aldea desbloquea tropas mejores (Escudero en nivel 2, Campeón en nivel 3).
- Un pueblo sin aldeas queda eliminado.
- Si nadie gana antes, al acabar la última ronda (25, 35 o 45 según el tamaño) gana quien tenga más puntos
  (3 por cada nivel de aldea + 1 por tropa).

### Alianzas

- Cada pueblo puede tener **un solo aliado**. Los aliados no pueden atacarse ni quitarse aldeas.
- Si al final **solo quedan dos pueblos y son aliados, ganan juntos**.
- Un bot acepta tu alianza salvo que ya tenga aliado, que le hayas traicionado o que **vayas ganando** (nadie quiere aliarse con el más fuerte). Si dice que no, el juego te explica por qué.
- Si se la propones a otra persona, le sale un cuadro para aceptar o rechazar.
- Romper una alianza es una **traición**: ese pueblo no volverá a aliarse contigo nunca.
- Desde la ronda 3, los bots también proponen alianzas (a cada pueblo, una sola vez).

## Lo que lo hace especial

- **Islas procedurales**: cada casilla recibe una altura hecha con *ruido de valor* (números al azar en una rejilla
  gruesa, mezclados suavemente, como en Minecraft) menos una caída hacia los bordes. Lo más bajo es mar, lo más alto
  montaña, y otro ruido ("humedad") decide los bosques. Las capitales se colocan lo más lejos posible unas de otras.
  Ver `Tablero.generar_mapa()`.
- **Música adaptativa**: en la partida suenan **a la vez** dos canciones, una tranquila (laúd) y otra de batalla
  (orquesta). Cuando hay un combate, el juego funde la tranquila con la de batalla y, al calmarse, vuelve poco a poco.
- **Ciclo de día y noche**: cada 4 rondas pasa un día. Al atardecer todo se tiñe de naranja, de noche de azul,
  y se encienden los fuegos de las aldeas, las antorchas de las tropas y las luciérnagas de los bosques
  (la luz se *suma* a la imagen: modo de fusión aditivo).

## Estructura del código

La **lógica** (no sabe nada de pygame) está separada de la **vista** (dibujo y ratón):

```
main.py              bucle principal: eventos -> actualizar -> dibujar
config.py            reglas y constantes (fácil de equilibrar)
eventos.py           el modelo "avisa" de lo que pasa y la vista lo anima
modelo/              las clases del diagrama UML
  tablero.py         Casilla, Tablero (mapa procedural y caminos)
  etnia.py           Etnia, Asentamiento, Tropa
  jugadores.py       Jugador (abstracta), JugadorHumano, JugadorBot
  juego.py           Juego (turnos, reparto de la isla y victoria)
vista/
  recursos.py        colores, fuentes, sprites, sonido y música, paneles y botones
  mundo.py           cámara, isla isométrica, mar, día y noche, minimapa, efectos y tropas animadas
  hud.py             interfaz de la partida
  pantallas.py       menú, partida (con el cartel de pasar el ratón), pantalla final y cuadro Sí/No
assets/              sprites PNG (low poly), fuentes, música y sonidos (.ogg), CREDITOS.txt
```

`Jugador.jugar_turno()` se llama una y otra vez durante el turno y devuelve `True` cuando acaba.
El bot hace **una** acción por llamada, así la vista puede animar cada movimiento (y la cámara lo sigue).

Los sprites son imágenes PNG low poly (`assets/sprites/`); `sprites.json` guarda el punto de
apoyo de cada una (los pies de una tropa, el centro de una casilla...).

## Decisiones de arte (para que no parezca "hecho por IA")

Lo que delata un trabajo generado por IA suele ser lo genérico: degradados morados, brillos por
todas partes, emojis como iconos, fuentes por defecto y estilos que cambian de un dibujo a otro.
Para evitarlo:

- **Un único estilo para todo**: una misma luz (arriba a la izquierda), una misma proyección y el mismo sombreado plano en tropas, edificios, casillas e iconos.
- **Paleta cerrada**: las sombras tiran a frío (violeta) y las luces a cálido (crema), en lugar de solo oscurecer o aclarar.
- **Identidad propia**: cada civilización tiene casco, arma, escudo y edificios reconocibles (penacho y templo romanos, cuernos y casa larga vikingos, turbante, cimitarra, camello y palacio con cúpulas árabes, kabuto y pagoda samuráis).
- **Interfaz facetada** a juego con el low poly, con fuentes con carácter (Lilita One y Kanit) e iconos dibujados para el juego.
- **Sensación al jugar** ("juice"): sacudida breve de pantalla, parón de impacto al golpear, números que rebotan, fragmentos al morir, ondas al capturar, rayo de luz al mejorar y saltos con aplastamiento al aterrizar.
- **Sonido grabado de verdad**: música orquestal y medieval de un compositor real y efectos grabados (espadas, monedas, pasos, un cuerno de guerra), en vez de pitidos generados.

Fuentes consultadas: [UX Collective: how to de-slopify your designs](https://uxdesign.cc/how-to-de-slopify-your-designs-4c40c57c1dc9),
[Seeles: how to avoid AI slop in game art](https://www.seeles.ai/resources/blogs/how-to-avoid-ai-slop-in-game-art),
[Unity: pixel art glossary](https://unity.com/glossary/pixel-art),
[Game feel in pygame](https://slicker.me/python/game_feel_pygame.htm).

## Créditos

- Fuentes [Lilita One](https://fonts.google.com/specimen/Lilita+One) y [Kanit](https://fonts.google.com/specimen/Kanit), licencia SIL Open Font License (ver `assets/fonts`).
- Música: "Master of the Feast", "Teller of the Tales" y "Five Armies" de Kevin MacLeod ([incompetech.com](https://incompetech.com)), licencia [Creative Commons BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- Fanfarria de victoria (Spring Spring), lamento de derrota (Kistol) y cuerno de guerra (Eldritch Grim), de [OpenGameArt.org](https://opengameart.org), licencia CC0.
- Efectos de sonido de [Kenney](https://kenney.nl) (RPG Audio, Impact Sounds, Interface Sounds y Music Jingles), licencia CC0.
- Detalle de qué archivo es cada uno en `assets/CREDITOS.txt`.
