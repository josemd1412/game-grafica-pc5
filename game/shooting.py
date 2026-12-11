"""Disparo del jugador: un rayo contra paredes y policías. Sin pygame ni OpenGL."""
import math

from game import config, level

PASO = 0.1            # metros que avanza el rayo en cada paso
ALCANCE = 60.0        # distancia máxima del rayo


def frente(yaw, pitch):
    """Vector unitario hacia donde mira el jugador (yaw y pitch en grados)."""
    yaw_r = math.radians(yaw)
    pitch_r = math.radians(pitch)
    return (math.cos(pitch_r) * math.cos(yaw_r),
            math.sin(pitch_r),
            math.cos(pitch_r) * math.sin(yaw_r))


def rayo_desde_camara(jugador, apuntando):
    """Punto (x, y, z) desde donde sale el disparo en tercera persona.

    La cámara está en la recta  hombro - frente * distancia  y mira hacia
    hombro + frente, así que el centro de la pantalla (la mira) es la recta
    que pasa por el "hombro" con dirección frente. El punto de esa recta que
    queda a la altura del pivote (ALTURA_PIVOTE) es justamente el hombro:
    el pivote sobre el jugador desplazado a la derecha.

    Disparar desde ahí tiene dos ventajas:
    - el rayo sigue exactamente la mira (misma recta que la cámara), y
    - sale junto al ladrón, no desde la cámara: un policía que esté entre la
      cámara y el ladrón no recibe el disparo, y el rayo no nace detrás de una pared.

    Si a la derecha del jugador hay una pared, el desplazamiento se acorta
    para que el hombro (y la cámara) no queden dentro del muro.
    render/camera.py usa esta misma función, así cámara y disparo coinciden."""
    lado = config.LADO_APUNTANDO if apuntando else config.LADO_CAMARA
    yaw_r = math.radians(jugador.yaw)
    derecha_x, derecha_z = -math.sin(yaw_r), math.cos(yaw_r)

    # Avanzar a la derecha en pasos pequeños hasta MARGEN_CAMARA antes de una pared
    libre = lado
    pasos = int((lado + config.MARGEN_CAMARA) / 0.05)
    for i in range(1, pasos + 1):
        d = i * 0.05
        if level.es_pared(jugador.x + derecha_x * d, jugador.z + derecha_z * d):
            libre = max(0.0, d - config.MARGEN_CAMARA)
            break
    libre = min(lado, libre)
    return (jugador.x + derecha_x * libre,
            config.ALTURA_PIVOTE,
            jugador.z + derecha_z * libre)


def disparo(x, z, yaw, pitch, policias, y=config.ALTURA_OJOS):
    """Rayo desde (x, y, z) (por defecto y = ALTURA_OJOS) hacia donde mira el jugador, en pasos de 0.1 m.
    Se detiene en una pared, el suelo o el techo (ALTURA_PARED).
    Un policía vivo es un cilindro de RADIO_POLICIA y altura ALTURA_POLICIA.
    Devuelve (policia, en_cabeza) del primero alcanzado, o (None, False).
    en_cabeza = la altura del impacto es >= ALTURA_CABEZA. No modifica al policía."""
    # Dirección del rayo: componente horizontal y vertical
    dx, dy, dz = frente(yaw, pitch)

    for i in range(1, int(ALCANCE / PASO) + 1):
        d = i * PASO
        px, py, pz = x + dx * d, y + dy * d, z + dz * d
        if py < 0 or py > config.ALTURA_PARED or level.es_pared(px, pz):
            return None, False
        for policia in policias:
            if (policia.vivo and py <= config.ALTURA_POLICIA
                    and math.hypot(px - policia.x, pz - policia.z) <= config.RADIO_POLICIA):
                return policia, py >= config.ALTURA_CABEZA
    return None, False
