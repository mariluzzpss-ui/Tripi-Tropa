"""Las pantallas del juego: el menú, la partida (con su pantalla final) y el cuadro de Sí/No."""
import math
import random
import types

import pygame

import eventos
from config import ANCHO, ALTO, ETNIAS, TAMAÑOS, TAMAÑO_INICIAL, RONDAS_POR_DIA
from modelo.juego import Juego
from modelo.jugadores import JugadorHumano
from modelo.tablero import Tablero
from vista import recursos as R
from vista.hud import Hud
from vista.mundo import Mundo


def preguntar(fondo, titulo, lineas, etnia, si="ACEPTAR", no="RECHAZAR"):
    """Enseña la pregunta encima de 'fondo' y devuelve True si el jugador elige 'si'.
    Mientras tanto la partida queda congelada. ENTER = sí, ESC = no."""
    ventana = pygame.display.get_surface()
    lienzo = R.lienzo(ANCHO, ALTO)
    fondo = fondo.copy()
    velo = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
    velo.fill((10, 8, 26, 160))
    fondo.blit(velo, (0, 0))
    alto = 196 + 28 * len(lineas)
    caja = pygame.Rect(ANCHO // 2 - 300, ALTO // 2 - alto // 2, 600, alto)
    boton_si = R.Boton((caja.x + 60, caja.bottom - 78, 210, 52), si, None, R.BOTON_VERDE, fuente=R.BOTON_GRANDE)
    boton_no = R.Boton((caja.right - 270, caja.bottom - 78, 210, 52), no, None, R.BOTON_ROJO, fuente=R.BOTON_GRANDE)
    reloj = pygame.time.Clock()
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.event.post(e)
                return False
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                if boton_si.contiene(e.pos):
                    R.reproducir("clic")
                    return True
                if boton_no.contiene(e.pos):
                    R.reproducir("clic")
                    return False
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_RETURN:
                    return True
                if e.key == pygame.K_ESCAPE:
                    return False
        raton = pygame.mouse.get_pos()
        lienzo.blit(fondo, (0, 0))
        R.panel(lienzo, caja, corte=20)
        pygame.draw.polygon(lienzo, R.COLOR_ETNIA[etnia], [(caja.x + 30, caja.y + 10), (caja.right - 30, caja.y + 10),
                                                           (caja.right - 40, caja.y + 16), (caja.x + 40, caja.y + 16)])
        R.dibujar(lienzo, R.nombre_emblema(etnia), caja.centerx, caja.y + 50)
        R.escribir(lienzo, titulo, caja.centerx, caja.y + 70, R.ORO_TEXTO, R.ETIQUETA, "centro")
        for i, linea in enumerate(lineas):
            R.escribir(lienzo, linea, caja.centerx, caja.y + 106 + i * 28, R.CREMA, R.CUERPO, "centro")
        boton_si.dibujar(lienzo, raton)
        boton_no.dibujar(lienzo, raton)
        R.dibujar(lienzo, "iconos/cursor", *raton)
        ventana.blit(lienzo, (0, 0))
        pygame.display.flip()
        reloj.tick(30)


class Pantalla:
    """Lo que tienen todas las pantallas. main.py les pasa el ratón y el teclado;
    cada pantalla solo cambia los métodos que necesita."""

    siguiente = None             # cuando no es None, main.py cambia a esa pantalla

    def clic(self, pos, boton):
        pass

    def soltar(self, pos, boton):
        pass

    def rueda(self, dx, dy):
        pass

    def tecla(self, tecla):
        pass


class Menu(Pantalla):
    """Elige quién lleva cada pueblo (una persona o un bot) y el tamaño de la isla.
    La isla del fondo es justo la que se va a jugar (misma semilla)."""

    def __init__(self, humanos=("Romanos",), tamaño=TAMAÑO_INICIAL):
        self.humanos = [e for e in ETNIAS if e in humanos]
        self.tamaño = tamaño
        self.tiempo = 0.0
        self.velo = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        self.velo.fill((14, 12, 34, 110))
        ancho, hueco = 250, 22
        x0 = ANCHO // 2 - (len(ETNIAS) * ancho + (len(ETNIAS) - 1) * hueco) // 2
        self.tarjetas = [pygame.Rect(x0 + i * (ancho + hueco), 214, ancho, 262) for i in range(len(ETNIAS))]
        self._nueva_isla()
        R.musica_menu()

    def _nueva_isla(self):
        self.semilla = random.randint(1000, 99999)
        tablero = Tablero(TAMAÑOS[self.tamaño][0])
        tablero.generar_mapa(self.semilla)
        self.mundo = Mundo(types.SimpleNamespace(tablero=tablero), hora=0.1)

    def _cambiar_tamaño(self, tamaño):
        self.tamaño = tamaño
        self._nueva_isla()

    def _alternar(self, etnia):
        """Clic en una tarjeta: ese pueblo pasa de persona a bot o al revés."""
        elegidos = set(self.humanos) ^ {etnia}
        self.humanos = [e for e in ETNIAS if e in elegidos]

    def _jugar(self):
        self.siguiente = Partida(self.humanos, self.tamaño, self.semilla)

    def _botones(self):
        """Los botones se crean cada vez porque su texto y su color cambian con lo elegido."""
        botones = []
        x = ANCHO // 2 - 330
        for nombre in TAMAÑOS:
            color = R.BOTON_ORO if nombre == self.tamaño else R.BOTON
            botones.append(R.Boton((x, 498, 140, 42), nombre, lambda n=nombre: self._cambiar_tamaño(n), color))
            x += 150
        botones.append(R.Boton((x + 10, 498, 200, 42), "OTRA ISLA", self._nueva_isla, R.BOTON))
        cuantos = len(self.humanos)
        texto = "VER A LOS BOTS" if cuantos == 0 else ("¡A JUGAR!" if cuantos == 1 else f"¡A JUGAR! · {cuantos} JUGADORES")
        w = 300 if cuantos <= 1 else 420
        botones.append(R.Boton((ANCHO // 2 - w // 2, 578, w, 62), texto, self._jugar, R.BOTON_VERDE, fuente=R.BOTON_GRANDE))
        return botones

    def clic(self, pos, boton):
        if boton != 1:
            return
        for b in self._botones():
            if b.contiene(pos):
                R.reproducir("clic")
                b.pulsar()
                return
        for etnia, rect in zip(ETNIAS, self.tarjetas):
            if rect.collidepoint(pos):
                R.reproducir("clic")
                self._alternar(etnia)

    def tecla(self, tecla):
        if tecla == pygame.K_RETURN:
            self._jugar()
        elif tecla == pygame.K_ESCAPE:
            pygame.event.post(pygame.event.Event(pygame.QUIT))
        elif tecla == pygame.K_m:
            R.alternar_sonido()
        elif pygame.K_1 <= tecla <= pygame.K_4:
            self._alternar(list(ETNIAS)[tecla - pygame.K_1])

    def actualizar(self, dt, raton):
        self.tiempo += dt
        self.mundo.cielo.hora += dt / 40                  # en el menú pasa un día entero cada 40 segundos
        limites = self.mundo.camara.limites               # la cámara da vueltas despacio sobre la isla
        self.mundo.camara.colocar(limites.centerx + math.cos(self.tiempo * 0.07) * limites.w * 0.3,
                                  limites.centery + math.sin(self.tiempo * 0.07) * limites.h * 0.3)
        self.mundo.actualizar(dt)

    def dibujar(self, sup, raton):
        self.mundo.dibujar(sup, {}, None)
        sup.blit(self.velo, (0, 0))
        self._titulo(sup)
        for etnia, rect in zip(ETNIAS, self.tarjetas):
            self._tarjeta(sup, etnia, rect, raton)
        R.escribir(sup, "ISLA", ANCHO // 2 - 344, 506, R.ORO_TEXTO, R.ETIQUETA, "der")
        R.escribir(sup, f"#{self.semilla}", ANCHO // 2 + 350, 508, R.GRIS, R.PEQUENA)
        for b in self._botones():
            b.dibujar(sup, raton)
        R.escribir(sup, "Clic en un pueblo: lo lleva una persona o un bot  ·  ENTER: jugar  ·  M: sonido",
                   ANCHO // 2, 676, R.GRIS, R.PEQUENA, "centro")

    def _titulo(self, sup):
        palabra = "TRIPI TROPA"
        anchos = [R.ancho(letra, R.LOGO) for letra in palabra]
        x = ANCHO // 2 - sum(anchos) // 2
        for i, letra in enumerate(palabra):
            y = 34 + math.sin(self.tiempo * 2.2 + i * 0.5) * 7
            for capa in range(7, 0, -1):                      # letras con volumen (extruidas)
                R.escribir(sup, letra, x + capa * 0.6, y + capa, R.oscurecer(R.ORO, 0.35 + capa * 0.05), R.LOGO, sombra=False)
            R.escribir(sup, letra, x, y, R.ORO_TEXTO, R.LOGO, sombra=False)
            x += anchos[i]
        R.escribir(sup, "Captura aldeas  ·  Entrena tropas con monedas  ·  Alíate... o traiciona",
                   ANCHO // 2, 172, R.CREMA, R.CUERPO, "centro")

    def _tarjeta(self, sup, etnia, rect, raton):
        humano = etnia in self.humanos
        encima = rect.collidepoint(raton)
        color = R.COLOR_ETNIA[etnia]
        r = rect.move(0, -8 if humano else (-3 if encima else 0))
        R.panel(sup, r, R.mezclar(R.PANEL, color, 0.25) if humano else R.PANEL, corte=16)
        if humano:
            pygame.draw.lines(sup, R.ORO_TEXTO, True, [(r.x + 16, r.y + 2), (r.right - 16, r.y + 2), (r.right - 2, r.y + 16),
                                                     (r.right - 2, r.bottom - 16), (r.right - 16, r.bottom - 2), (r.x + 16, r.bottom - 2),
                                                     (r.x + 2, r.bottom - 16), (r.x + 2, r.y + 16)], 3)
        base_x, base_y = r.centerx, r.y + 140
        R.dibujar(sup, "casillas/llanura_1", base_x, base_y + 16)
        salto = abs(math.sin(self.tiempo * 4)) * 8 if (humano or encima) else 0
        if humano:
            pygame.draw.ellipse(sup, R.ORO_TEXTO, (base_x - 38, base_y - 16, 76, 32), 3)
        R.dibujar(sup, R.nombre_tropa("Campeón", etnia), base_x, base_y - salto)
        R.escribir(sup, etnia.upper(), r.centerx, r.y + 182, R.aclarar(color, 0.3), R.ETIQUETA, "centro")
        etiqueta = f"JUGADOR {self.humanos.index(etnia) + 1}" if humano else "BOT"
        pastilla = pygame.Rect(r.centerx - 80, r.y + 214, 160, 34)
        R.panel(sup, pastilla, R.BOTON_VERDE if humano else R.BOTON, corte=8)
        R.escribir(sup, etiqueta, pastilla.centerx, pastilla.y + 6, R.CREMA if humano else R.GRIS, R.ETIQUETA, "centro")


# Qué sonido acompaña a cada aviso del modelo
SONIDOS = {"mover": "paso", "ataque": "golpe", "muerte": "muerte", "captura": "captura",
           "entrenar": "entrenar", "mejora": "mejora", "alianza": "alianza", "ruptura": "ruptura"}
# Avisos que la cámara sigue cuando juega un bot (y en qué casilla ocurren)
DONDE = {"mover": lambda d: d["destino"], "ataque": lambda d: d["objetivo"].casilla,
         "entrenar": lambda d: d["tropa"].casilla, "captura": lambda d: d["asentamiento"].casilla,
         "mejora": lambda d: d["asentamiento"].casilla}


class Partida(Pantalla):
    def __init__(self, humanos, tamaño, semilla=None):
        self.humanos_elegidos, self.tamaño = list(humanos), tamaño
        self.juego = Juego(humanos, tamaño, semilla)
        self.juego.iniciar_el_juego()
        self.humanos = [j for j in self.juego.jugadores if isinstance(j, JugadorHumano)]
        for jugador in self.humanos:
            jugador.preguntar = self.preguntar_alianza
        self.mundo = Mundo(self.juego)
        self.hud = Hud(self)
        self.capa = R.lienzo(ANCHO, ALTO)      # el mundo se dibuja aparte para poder hacerlo temblar
        self.sel = None              # casilla seleccionada
        self.cursor = None           # casilla bajo el ratón
        self.espera = 0.6
        self.fin = None              # None mientras se juega; al acabar: dict con el resultado
        self.botones_fin = []
        self.arrastre = None         # [punto donde se pulsó, cámara en ese momento, ¿se ha movido?]
        self.tension = 0.0           # 0 = paz ... 1 = batalla (para la música)
        self.pase = None             # con varios jugadores: a quién hay que pasarle el ratón
        self.ultimo_humano = None
        self.camaras = {}            # dónde dejó la cámara cada jugador al acabar su turno
        self._empieza_turno(self.juego.get_jugador_actual().etnia)
        R.musica_partida()

    # ---------- quién mira ----------
    @property
    def yo(self):
        """Desde qué pueblo se ve la interfaz: el humano que juega ahora o, mientras juegan los
        bots, el último humano que jugó. Si solo hay bots, el que esté jugando."""
        actual = self.juego.get_jugador_actual()
        if actual in self.humanos:
            return actual.etnia
        return self.ultimo_humano or actual.etnia

    @property
    def unico(self):
        """La etnia de la persona si solo juega una (entonces los mensajes le hablan de 'tú')."""
        return self.humanos[0].etnia if len(self.humanos) == 1 else None

    def es_humano(self, etnia):
        return etnia.jugador in self.humanos

    def numero(self, etnia):
        """Jugador 1, 2... según el orden del menú."""
        return self.humanos.index(etnia.jugador) + 1

    def es_turno_humano(self):
        return self.juego.get_jugador_actual() in self.humanos and not self.fin and not self.pase

    def _empieza_turno(self, etnia):
        if not self.es_humano(etnia):
            return
        self.ultimo_humano = etnia
        R.reproducir("turno")
        if etnia in self.camaras:                         # la cámara vuelve a donde la dejó
            self.mundo.camara.mirar(*self.camaras[etnia])
        elif etnia.asentamientos:                         # la primera vez, a su capital
            self.mundo.camara.mirar(*self.mundo.punto(etnia.asentamientos[0].casilla))
        if len(self.humanos) > 1:
            self.pase = etnia
        else:
            self.hud.poner_cinta("¡TU TURNO!", R.ORO_TEXTO)

    # ---------- acciones del jugador (las llama la interfaz) ----------
    def entrenar(self, tipo):
        if not self.sel.asentamiento.entrenar_tropa(tipo):
            R.reproducir("error")

    def mejorar(self):
        if not self.sel.asentamiento.mejorar():
            R.reproducir("error")

    def terminar_turno(self):
        jugador = self.juego.get_jugador_actual()
        if jugador in self.humanos:
            self.camaras[jugador.etnia] = (self.mundo.camara.x, self.mundo.camara.y)
            jugador.turno_terminado = True

    def proponer_alianza(self, etnia):
        if not self.juego.get_jugador_actual().solicitar_alianza(etnia):
            motivo = etnia.jugador.motivo_rechazo(self.yo)
            self.hud.aviso(f"Los {etnia.tipo} dicen que no: {motivo}" if motivo else f"Los {etnia.tipo} rechazan la alianza", R.ROJO)
            R.reproducir("error")

    def romper_alianza(self, etnia):
        if self._preguntar("¿ROMPER LA ALIANZA?", [f"Los {etnia.tipo} podrán atacaros de nuevo",
                                                     "y nunca volverán a aliarse con vosotros."], etnia.tipo, "ROMPER", "CANCELAR"):
            self.yo.romper_alianza(etnia)

    def preguntar_alianza(self, propone, invitada):
        """El modelo llama aquí cuando alguien propone una alianza a una persona."""
        if self.unico:
            lineas = [f"Los {propone.tipo} quieren aliarse contigo."]
        else:
            lineas = [f"Los {propone.tipo} proponen una alianza a los {invitada.tipo}.",
                      f"Decide el jugador {self.numero(invitada)} ({invitada.tipo})."]
        lineas += ["No podréis atacaros y, si al final solo", "quedáis vosotros, ganáis juntos."]
        return self._preguntar("PROPUESTA DE ALIANZA", lineas, propone.tipo)

    def _preguntar(self, titulo, lineas, etnia, si="ACEPTAR", no="RECHAZAR"):
        fondo = R.lienzo(ANCHO, ALTO)
        self.dibujar(fondo, (-100, -100))                  # la partida de fondo, sin cursor
        return preguntar(fondo, titulo, lineas, etnia, si, no)

    # ---------- entrada ----------
    def clic(self, pos, boton):
        if self.fin:
            for b in self.botones_fin:
                if b.contiene(pos):
                    R.reproducir("clic")
                    b.pulsar()
            return
        if self.pase:                                     # "pásale el ratón": un clic y empieza su turno
            if boton == 1:
                R.reproducir("clic")
                self.pase = None
            return
        if boton == 3:
            self.sel = None
            return
        if self.hud.clic(pos):
            return
        self.arrastre = [pos, (self.mundo.camara.x, self.mundo.camara.y), False]

    def soltar(self, pos, boton):
        """Al soltar el botón: si no se ha arrastrado el mapa, era un clic en una casilla."""
        if boton == 1 and self.arrastre:
            movido = self.arrastre[2]
            self.arrastre = None
            if not movido:
                self._clic_mapa(pos)

    def rueda(self, dx, dy):
        self.mundo.camara.mover(dx * 40, -dy * 40)

    def _clic_mapa(self, pos):
        c = self._casilla(pos)
        juego = self.juego
        if c:
            R.reproducir("clic")
        if c and self.sel and self.sel.tropa and self.es_turno_humano() and self.sel.tropa.etnia is self.yo:
            tropa = self.sel.tropa
            suelo = self.mundo.casilla_suelo(pos)
            if c is self.sel and suelo in juego.casillas_para_mover(tropa):
                c = suelo                     # la tropa tapa la casilla de detrás: se entiende que quieres ir ahí
            if c in juego.casillas_para_mover(tropa):
                tropa.moverse(c)
                self.sel = c
                return
            if c.tropa in juego.objetivos_de(tropa):
                tropa.atacar(c.tropa)
                self.sel = tropa.casilla if tropa.vida > 0 else None
                return
        self.sel = c

    def tecla(self, tecla):
        if self.pase and tecla in (pygame.K_RETURN, pygame.K_SPACE):
            self.pase = None
        elif tecla == pygame.K_ESCAPE:
            self.sel = None
        elif tecla in (pygame.K_RETURN, pygame.K_n) and self.es_turno_humano():
            self.terminar_turno()
        elif tecla == pygame.K_m:
            R.alternar_sonido()

    def _casilla(self, pos):
        c = self.mundo.casilla_en(pos)
        return c if c and c.tipo != "agua" else None

    # ---------- avance del juego ----------
    def actualizar(self, dt, raton):
        for tipo, datos in eventos.recoger():
            self.mundo.reaccionar(tipo, datos)
            self.hud.reaccionar(tipo, datos)
            if tipo in SONIDOS:
                R.reproducir(SONIDOS[tipo])
            if tipo in ("ataque", "muerte"):
                self.tension = 1.0                        # hay pelea: entra la música de batalla
            if tipo == "monedas" and self.es_humano(datos["etnia"]) and datos["cantidad"] > 0:
                R.reproducir("monedas")
            if tipo in DONDE and self.juego.get_jugador_actual() not in self.humanos and not self.arrastre:
                self.mundo.enfocar(DONDE[tipo](datos))     # la cámara sigue lo que hacen los bots
        self._mover_camara(dt, raton)
        self.tension = max(0.0, self.tension - dt / 14)          # la batalla se va calmando en unos 14 s
        if not self.fin:
            R.tension(self.tension, dt)
        rondas = self.juego.turno / len(self.juego.jugadores)
        self.mundo.cielo.avanzar_hacia(0.12 + rondas / RONDAS_POR_DIA, dt)
        self.cursor = self._casilla(raton) if not self.pase else None
        self.hud.actualizar(dt)
        efectos = self.mundo.efectos
        if efectos.congelado > 0:              # parón de impacto: el golpe "pesa"
            efectos.congelado -= dt
            return
        self.mundo.actualizar(dt)
        if self.fin:
            return
        self._comprobar_final()
        if self.fin or self.pase:
            return
        acelerar = pygame.key.get_pressed()[pygame.K_SPACE]
        self.espera -= dt * (4 if acelerar else 1)
        if self.espera <= 0 and self.mundo.quieto() and self.mundo.camara.quieta():
            jugador = self.juego.get_jugador_actual()
            if jugador.jugar_turno():
                self.juego.siguiente_turno()
                self.sel = None
                self._empieza_turno(self.juego.get_jugador_actual().etnia)    # en el acto, sin esperar un fotograma
            self.espera = jugador.pausa

    def _mover_camara(self, dt, raton):
        """Arrastrar con el ratón, o las flechas / WASD."""
        camara = self.mundo.camara
        if self.arrastre:
            inicio, (cx, cy), movido = self.arrastre
            dx, dy = raton[0] - inicio[0], raton[1] - inicio[1]
            if movido or math.hypot(dx, dy) > 8:          # se ha movido de verdad: es un arrastre, no un clic
                self.arrastre[2] = True
                camara.colocar(cx - dx, cy - dy)
        teclas = pygame.key.get_pressed()
        vx = (teclas[pygame.K_RIGHT] or teclas[pygame.K_d]) - (teclas[pygame.K_LEFT] or teclas[pygame.K_a])
        vy = (teclas[pygame.K_DOWN] or teclas[pygame.K_s]) - (teclas[pygame.K_UP] or teclas[pygame.K_w])
        if vx or vy:
            camara.mover(vx * 700 * dt, vy * 700 * dt)

    def _comprobar_final(self):
        juego = self.juego
        ganador = juego.comprobar_victoria()
        todos_caidos = bool(self.humanos) and all(h.etnia.esta_eliminada() for h in self.humanos)
        if not ganador and not todos_caidos:
            return
        ganadores = juego.ganadores(ganador) if ganador else []
        nombres = " Y LOS ".join(e.tipo.upper() for e in ganadores)
        if self.unico:                                    # una persona contra los bots
            fiesta = self.unico in ganadores
            titulo = "¡VICTORIA!" if fiesta else ("TU PUEBLO HA CAÍDO" if todos_caidos else "DERROTA")
            color = R.ORO_TEXTO if fiesta else R.ROJO
        elif not ganadores:                               # varias personas y han caído todas
            fiesta, titulo, color = False, "HAN GANADO LOS BOTS", R.ROJO
        else:
            fiesta, titulo, color = True, f"¡GANAN LOS {nombres}!", R.aclarar(R.COLOR_ETNIA[ganadores[0].tipo], 0.3)
        self.fin = {"titulo": titulo, "color": color, "ganadores": ganadores, "fiesta": fiesta}
        self.sel = None
        R.musica_final(fiesta)
        if fiesta:                                        # fiesta: confeti de colores
            colores = list(R.COLOR_ETNIA.values()) + [R.ORO_TEXTO]
            for _ in range(8):
                x, y = self.mundo.camara.a_mundo(random.randint(200, ANCHO - 200), random.randint(100, 300))
                self.mundo.efectos.fragmentos(x, y, colores, 16)
                self.mundo.efectos.chispas(x, y, random.choice(colores), 14, 300)
        self.botones_fin = [
            R.Boton((ANCHO // 2 - 230, ALTO // 2 + 150, 210, 54), "OTRA VEZ", self._otra_vez, R.BOTON_VERDE, fuente=R.BOTON_GRANDE),
            R.Boton((ANCHO // 2 + 20, ALTO // 2 + 150, 210, 54), "MENÚ", self._menu, fuente=R.BOTON_GRANDE),
        ]

    def _otra_vez(self):
        self.siguiente = Partida(self.humanos_elegidos, self.tamaño, random.randint(1000, 99999))

    def _menu(self):
        self.siguiente = Menu(self.humanos_elegidos, self.tamaño)

    # ---------- dibujo ----------
    def dibujar(self, sup, raton):
        self.mundo.dibujar(self.capa, self._resaltos(), self.juego.get_jugador_actual().etnia)
        dx, dy = self.mundo.efectos.desplazamiento()
        if dx or dy:                                            # la sacudida solo mueve el mundo, no la interfaz
            sup.fill(R.MAR_PROFUNDO)
        sup.blit(self.capa, (round(dx), round(dy)))
        if self.fin:
            self._pantalla_final(sup, raton)
        elif self.pase:
            self._pantalla_pase(sup)
        else:
            self.hud.dibujar(sup, raton)

    def _resaltos(self):
        resaltos = {}
        if self.cursor and not self.fin:
            resaltos[self.cursor] = "cursor"
        c = self.sel
        if c and not self.fin:
            if c.tropa and c.tropa.etnia is self.yo and self.es_turno_humano():
                for destino in self.juego.casillas_para_mover(c.tropa):
                    resaltos[destino] = "mover"
                for enemigo in self.juego.objetivos_de(c.tropa):
                    resaltos[enemigo.casilla] = "atacar"
            resaltos[c] = "seleccion"
        return resaltos

    def _pantalla_pase(self, sup):
        """Con varios jugadores en el mismo ordenador: cartel para pasarse el ratón."""
        etnia = self.pase
        velo = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        velo.fill((10, 8, 26, 130))
        sup.blit(velo, (0, 0))
        color = R.COLOR_ETNIA[etnia.tipo]
        caja = pygame.Rect(ANCHO // 2 - 300, ALTO // 2 - 150, 600, 300)
        R.panel(sup, caja, R.mezclar(R.PANEL, color, 0.18), corte=22)
        pygame.draw.rect(sup, color, (caja.x + 40, caja.y + 12, caja.w - 80, 6))
        emblema = pygame.transform.scale(R.imagen(R.nombre_emblema(etnia.tipo)), (66, 66))
        sup.blit(emblema, (caja.centerx - 33, caja.y + 30 + math.sin(self.mundo.tiempo * 3) * 4))
        R.escribir(sup, f"JUGADOR {self.numero(etnia)}", caja.centerx, caja.y + 106, R.GRIS, R.ETIQUETA, "centro")
        R.escribir(sup, f"TURNO DE LOS {etnia.tipo.upper()}", caja.centerx, caja.y + 132, R.aclarar(color, 0.3), R.TITULO, "centro")
        R.escribir(sup, f"Ronda {self.juego.ronda}  ·  {etnia.monedas} monedas", caja.centerx, caja.y + 194, R.CREMA, R.CUERPO, "centro")
        if int(self.mundo.tiempo * 2) % 2 == 0:
            R.escribir(sup, "Pásale el ratón y haz clic para empezar", caja.centerx, caja.y + 240, R.ORO_TEXTO, R.CUERPO, "centro")

    def _pantalla_final(self, sup, raton):
        velo = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        velo.fill((10, 8, 26, 150))
        sup.blit(velo, (0, 0))
        caja = pygame.Rect(ANCHO // 2 - 300, ALTO // 2 - 230, 600, 460)
        R.panel(sup, caja, corte=22)
        titulo, color = self.fin["titulo"], self.fin["color"]
        fuente = R.TITULO if R.ancho(titulo, R.TITULO) < caja.w - 40 else R.BOTON_GRANDE
        rebote = math.sin(self.mundo.tiempo * 3) * 4
        R.escribir(sup, titulo, caja.centerx, caja.y + 26 + rebote, color, fuente, "centro")
        ganadores = self.fin["ganadores"]
        if ganadores and self.unico:
            nombres = " y los ".join(e.tipo for e in ganadores)
            R.escribir(sup, f"Ganan los {nombres}", caja.centerx, caja.y + 88,
                       R.aclarar(R.COLOR_ETNIA[ganadores[0].tipo], 0.25), R.CUERPO, "centro")
        else:
            R.escribir(sup, f"Partida terminada en la ronda {min(self.juego.ronda, self.juego.max_rondas)}",
                       caja.centerx, caja.y + 88, R.CREMA, R.CUERPO, "centro")
        R.escribir(sup, "Puntos: 3 por cada nivel de aldea + 1 por tropa", caja.centerx, caja.bottom - 116,
                   R.GRIS, R.PEQUENA, "centro")
        cabecera = caja.y + 140
        for etiqueta, x in (("PUEBLO", caja.x + 50), ("ALDEAS", caja.x + 340), ("TROPAS", caja.x + 440), ("PUNTOS", caja.right - 40)):
            R.escribir(sup, etiqueta, x, cabecera, R.GRIS, R.PEQUENA, "izq" if etiqueta == "PUEBLO" else "der")
        orden = sorted(self.juego.jugadores, key=lambda j: -j.etnia.puntuacion())
        for i, j in enumerate(orden):
            e, y = j.etnia, cabecera + 32 + i * 40
            caido = e.esta_eliminada()
            if e in ganadores:                                  # fila resaltada para los que ganan
                pygame.draw.rect(sup, R.mezclar(R.PANEL, R.ORO, 0.25), (caja.x + 20, y - 6, caja.w - 40, 36), border_radius=6)
            R.dibujar(sup, R.nombre_emblema(e.tipo), caja.x + 36, y + 14)
            nombre = R.escribir(sup, e.tipo, caja.x + 56, y, R.GRIS if caido else R.aclarar(R.COLOR_ETNIA[e.tipo], 0.25), R.CUERPO)
            quien = f"J{self.numero(e)}" if self.es_humano(e) else "BOT"
            R.escribir(sup, quien, nombre.right + 10, y + 3, R.GRIS, R.PEQUENA)
            R.escribir(sup, str(len(e.asentamientos)), caja.x + 340, y, R.CREMA, R.ETIQUETA, "der")
            R.escribir(sup, str(len(e.tropas)), caja.x + 440, y, R.CREMA, R.ETIQUETA, "der")
            R.escribir(sup, str(e.puntuacion()), caja.right - 40, y, R.ORO_TEXTO, R.ETIQUETA, "der")
        for b in self.botones_fin:
            b.dibujar(sup, raton)
        self.mundo.efectos.dibujar_particulas(sup, self.mundo.camara)
