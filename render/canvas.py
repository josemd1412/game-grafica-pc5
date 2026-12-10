"""Ventana PyGame con OpenGL en proyección ortográfica 2D.

Coordenadas en píxeles, (0, 0) arriba a la izquierda, Y hacia abajo.
Los colores de todo render/ son tuplas (R, G, B) de 0 a 255.
"""
from game import config


def iniciar_ventana():
    """Inicia pygame, abre la ventana OpenGL, fija gluOrtho2D y activa la transparencia."""
    raise NotImplementedError


def limpiar(color):
    """Borra la pantalla con ese color."""
    raise NotImplementedError


def capturar(ruta):
    """Guarda en un PNG lo dibujado hasta ahora (llamar ANTES de pygame.display.flip())."""
    raise NotImplementedError
