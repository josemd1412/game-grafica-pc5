"""Disparo del jugador: un rayo contra paredes y policías. Sin pygame ni OpenGL."""
import math

from game import config, level

PASO = 0.1            # metros que avanza el rayo en cada paso
ALCANCE = 60.0        # distancia máxima del rayo


def disparo(x, z, yaw, pitch, policias):
    """Rayo desde (x, ALTURA_OJOS, z) hacia donde mira el jugador, en pasos de 0.1 m.
    Se detiene en una pared, el suelo o el techo (ALTURA_PARED).
    Un policía vivo es un cilindro de RADIO_POLICIA y altura ALTURA_POLICIA.
    Devuelve (policia, en_cabeza) del primero alcanzado, o (None, False).
    en_cabeza = la altura del impacto es >= ALTURA_CABEZA. No modifica al policía."""
    yaw_r = math.radians(yaw)
    pitch_r = math.radians(pitch)
    # Dirección del rayo: componente horizontal y vertical
    dx = math.cos(pitch_r) * math.cos(yaw_r)
    dy = math.sin(pitch_r)
    dz = math.cos(pitch_r) * math.sin(yaw_r)

    for i in range(1, int(ALCANCE / PASO) + 1):
        d = i * PASO
        px, py, pz = x + dx * d, config.ALTURA_OJOS + dy * d, z + dz * d
        if py < 0 or py > config.ALTURA_PARED or level.es_pared(px, pz):
            return None, False
        for policia in policias:
            if (policia.vivo and py <= config.ALTURA_POLICIA
                    and math.hypot(px - policia.x, pz - policia.z) <= config.RADIO_POLICIA):
                return policia, py >= config.ALTURA_CABEZA
    return None, False
