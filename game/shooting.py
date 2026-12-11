"""Disparo del jugador: un rayo contra paredes y policías. Sin pygame ni OpenGL."""
import math

from game import config, level


def disparo(x, z, yaw, pitch, policias):
    """Rayo desde (x, ALTURA_OJOS, z) hacia donde mira el jugador, en pasos de 0.1 m.
    Se detiene en una pared, el suelo o el techo (ALTURA_PARED).
    Un policía vivo es un cilindro de RADIO_POLICIA y altura ALTURA_POLICIA.
    Devuelve (policia, en_cabeza) del primero alcanzado, o (None, False).
    en_cabeza = la altura del impacto es >= ALTURA_CABEZA. No modifica al policía."""
    raise NotImplementedError
