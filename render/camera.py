"""Cámara en primera persona con gluLookAt (semana 10)."""
import math

from OpenGL.GLU import gluLookAt

from game import config


def aplicar(jugador):
    """Llamar después de canvas.modo_3d(): coloca el ojo en (x, ALTURA_OJOS, z) mirando
    según jugador.yaw y jugador.pitch. Frente = (cos yaw·cos pitch, sin pitch, sin yaw·cos pitch)."""
    yaw = math.radians(jugador.yaw)
    pitch = math.radians(jugador.pitch)

    # Vector hacia donde mira el jugador
    frente_x = math.cos(yaw) * math.cos(pitch)
    frente_y = math.sin(pitch)
    frente_z = math.sin(yaw) * math.cos(pitch)

    # El ojo está a la altura de la cabeza
    ojo_x, ojo_y, ojo_z = jugador.x, config.ALTURA_OJOS, jugador.z

    # gluLookAt(ojo, punto al que mira, arriba). Arriba es siempre +y.
    gluLookAt(ojo_x, ojo_y, ojo_z,
              ojo_x + frente_x, ojo_y + frente_y, ojo_z + frente_z,
              0.0, 1.0, 0.0)
