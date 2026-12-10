"""Ventana PyGame con OpenGL en proyección ortográfica 2D.

Coordenadas en píxeles, (0, 0) arriba a la izquierda, Y hacia abajo.
Los colores de todo render/ son tuplas (R, G, B) de 0 a 255.
"""
import pygame
from pygame.locals import DOUBLEBUF, OPENGL
from OpenGL.GL import *
from OpenGL.GLU import gluOrtho2D

from game import config


def iniciar_ventana():
    """Inicia pygame, abre la ventana OpenGL, fija gluOrtho2D y activa la transparencia."""
    pygame.init()
    # No pedimos un perfil "core": usamos el modo inmediato (glBegin/glEnd).
    pygame.display.set_mode((config.ANCHO, config.ALTO), DOUBLEBUF | OPENGL)
    pygame.display.set_caption("Tres Voces")
    glViewport(0, 0, config.ANCHO, config.ALTO)

    # Proyección 2D: izquierda, derecha, abajo, arriba.
    # Como "abajo" es ALTO y "arriba" es 0, la Y crece hacia abajo.
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluOrtho2D(0, config.ANCHO, config.ALTO, 0)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()

    # Transparencia: el color nuevo se mezcla con el fondo según su alfa.
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)


def limpiar(color):
    """Borra la pantalla con ese color."""
    r, g, b = color
    # OpenGL usa colores de 0 a 1.
    glClearColor(r / 255, g / 255, b / 255, 1.0)
    glClear(GL_COLOR_BUFFER_BIT)


def capturar(ruta):
    """Guarda en un PNG lo dibujado hasta ahora (llamar ANTES de pygame.display.flip())."""
    tam = (config.ANCHO, config.ALTO)
    # Sin relleno al final de cada fila de píxeles.
    glPixelStorei(GL_PACK_ALIGNMENT, 1)
    datos = glReadPixels(0, 0, config.ANCHO, config.ALTO, GL_RGB, GL_UNSIGNED_BYTE)
    # glReadPixels entrega primero la fila de ABAJO; el True voltea la imagen.
    imagen = pygame.image.fromstring(datos, tam, "RGB", True)
    pygame.image.save(imagen, ruta)
