"""Ventana PyGame con OpenGL: modo 3D (perspectiva) y modo 2D (HUD y menús)."""
import pygame
from OpenGL.GL import *
from OpenGL.GLU import gluOrtho2D, gluPerspective

from game import config


def iniciar_ventana():
    """Abre la ventana y activa la transparencia."""
    pygame.init()
    pygame.display.gl_set_attribute(pygame.GL_DEPTH_SIZE, 24)
    pygame.display.set_mode((config.ANCHO, config.ALTO), pygame.DOUBLEBUF | pygame.OPENGL)
    pygame.display.set_caption("Tres Balas")
    glViewport(0, 0, config.ANCHO, config.ALTO)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    modo_2d()


def modo_3d():
    """Perspectiva con prueba de profundidad. Deja activa la matriz MODELVIEW identidad."""
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(config.CAMPO_VISION, config.ANCHO / config.ALTO, 0.05, 200.0)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    glEnable(GL_DEPTH_TEST)


def modo_2d():
    """Píxeles, (0, 0) arriba a la izquierda, sin profundidad. Para HUD y menús."""
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluOrtho2D(0, config.ANCHO, config.ALTO, 0)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    glDisable(GL_DEPTH_TEST)


def limpiar(color):
    glClearColor(color[0] / 255, color[1] / 255, color[2] / 255, 1)
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)


def capturar(ruta):
    """Guarda en PNG lo dibujado (llamar ANTES de pygame.display.flip())."""
    datos = glReadPixels(0, 0, config.ANCHO, config.ALTO, GL_RGB, GL_UNSIGNED_BYTE)
    imagen = pygame.image.frombuffer(datos, (config.ANCHO, config.ALTO), "RGB")
    pygame.image.save(pygame.transform.flip(imagen, False, True), ruta)


def capturar_raton(activo):
    """Oculta y encierra el mouse para mover la cámara.

    El modo relativo de SDL bloquea el puntero desde el primer momento, aunque no se
    haya hecho clic en la ventana (en Wayland, set_grab solo no basta: el cursor se
    queda en el borde y la cámara deja de girar)."""
    if hasattr(pygame.mouse, "set_relative_mode"):
        pygame.mouse.set_relative_mode(activo)
    pygame.event.set_grab(activo)
    pygame.mouse.set_visible(not activo)
    pygame.mouse.get_rel()      # descarta el salto acumulado
