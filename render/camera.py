"""Cámara en tercera persona (como GTA VI) con gluLookAt (semana 10).

La cámara orbita un pivote a ALTURA_PIVOTE sobre el ladrón, desplazado hacia
su hombro derecho. Al mirar arriba la cámara baja y al mirar abajo sube.
"""
from OpenGL.GLU import gluLookAt

from game import config, level, shooting

PASO = 0.05   # metros con los que se recorre la recta para buscar paredes


def _libre(x, y, z):
    """True si el punto (x, y, z) no está en una pared ni cerca del suelo o del techo."""
    if y < config.MARGEN_CAMARA or y > config.ALTURA_PARED - config.MARGEN_CAMARA:
        return False
    return not level.es_pared(x, z)


def posicion_tercera(jugador, apuntando):
    """Devuelve (ojo, objetivo), cada uno (x, y, z). No llama a OpenGL.

    hombro  = pivote desplazado a la derecha (shooting.rayo_desde_camara)
    ojo     = hombro - frente * distancia   (detrás, según yaw y pitch)
    objetivo = hombro + frente
    Así la dirección ojo -> objetivo es exactamente frente(yaw, pitch) y el
    centro de la pantalla (la mira) coincide con el rayo del disparo.
    Si hay pared, suelo o techo entre el hombro y el ojo, la cámara se acerca
    por la misma recta hasta MARGEN_CAMARA antes del obstáculo."""
    distancia = config.DISTANCIA_APUNTANDO if apuntando else config.DISTANCIA_CAMARA
    fx, fy, fz = shooting.frente(jugador.yaw, jugador.pitch)
    hx, hy, hz = shooting.rayo_desde_camara(jugador, apuntando)

    # Recorrer hacia atrás desde el hombro; parar al primer obstáculo
    libre = distancia
    pasos = int((distancia + config.MARGEN_CAMARA) / PASO)
    for i in range(1, pasos + 1):
        d = i * PASO
        if not _libre(hx - fx * d, hy - fy * d, hz - fz * d):
            libre = max(0.0, d - config.MARGEN_CAMARA)
            break
    libre = min(distancia, libre)

    ojo = (hx - fx * libre, hy - fy * libre, hz - fz * libre)
    objetivo = (hx + fx, hy + fy, hz + fz)
    return ojo, objetivo


def aplicar(jugador, apuntando=False):
    """Llamar después de canvas.modo_3d(): coloca la cámara detrás del ladrón."""
    ojo, objetivo = posicion_tercera(jugador, apuntando)
    # gluLookAt(ojo, punto al que mira, arriba). Arriba es siempre +y.
    gluLookAt(ojo[0], ojo[1], ojo[2],
              objetivo[0], objetivo[1], objetivo[2],
              0.0, 1.0, 0.0)
