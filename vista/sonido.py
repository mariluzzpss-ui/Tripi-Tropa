"""Efectos de sonido sintetizados en código (ondas cuadradas estilo consola antigua).

No hay archivos de audio: cada sonido se calcula una vez al arrancar.
Si el ordenador no tiene audio, el juego sigue funcionando en silencio.
"""
import math
import random
from array import array

import pygame

FRECUENCIA = 22050
_sonidos = {}
activado = True


def _onda(notas, duracion, volumen=0.22, ruido=False):
    """notas: lista de frecuencias (Hz) que se reproducen una tras otra."""
    muestras = array("h")
    total = int(FRECUENCIA * duracion)
    for i in range(total):
        nota = notas[min(len(notas) - 1, i * len(notas) // total)]
        if ruido:
            valor = random.uniform(-1, 1)
        else:
            valor = 1 if math.sin(2 * math.pi * nota * i / FRECUENCIA) >= 0 else -1
        envolvente = (1 - i / total) ** 1.5
        muestras.append(int(valor * volumen * envolvente * 32767))
    return pygame.mixer.Sound(buffer=muestras.tobytes())


def iniciar():
    global activado
    try:
        pygame.mixer.init(FRECUENCIA, -16, 1, 512)
        _sonidos.update({
            "clic": _onda([700, 900], 0.05),
            "paso": _onda([260, 330], 0.06, 0.15),
            "golpe": _onda([180], 0.12, 0.3, ruido=True),
            "muerte": _onda([420, 330, 250, 170, 110], 0.35),
            "captura": _onda([523, 659, 784, 1046], 0.35),
            "entrenar": _onda([500, 640, 800], 0.16),
            "mejora": _onda([392, 523, 659, 784, 1046], 0.45),
            "alianza": _onda([523, 784], 0.3),
            "ruptura": _onda([392, 330, 262], 0.3),
            "turno": _onda([660, 880], 0.14),
            "error": _onda([120, 100], 0.12),
            "victoria": _onda([523, 659, 784, 659, 784, 1046, 1046], 0.9),
            "derrota": _onda([392, 349, 311, 262, 196], 0.9),
        })
    except pygame.error:
        activado = False


def reproducir(nombre):
    if activado and nombre in _sonidos:
        _sonidos[nombre].play()


def alternar():
    global activado
    activado = not activado
