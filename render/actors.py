"""Policías 3D hechos con cubos y la pistola en primera persona.

Modelado jerárquico: cada parte (pierna, brazo, cabeza...) es un cubo escalado que se
coloca con glTranslatef / glRotatef dentro de glPushMatrix / glPopMatrix, de modo que
las partes heredan la posición y el giro del cuerpo.
"""
import math

from OpenGL.GL import *

from game import config

# Brillo de cada cara según su orientación (da volumen sin luces ni texturas)
_ARRIBA, _FRENTE, _LADO, _ABAJO = 1.0, 0.85, 0.7, 0.5

_AZUL = config.AZUL_POLICIA
_AZUL_OSCURO = (30, 60, 140)
_PIEL = (235, 190, 150)
_DORADO = (255, 198, 92)
_NEGRO = (30, 30, 40)
_ROJO = (255, 59, 59)
_AMARILLO = (255, 230, 120)


def _tono(color, k):
    """Color 0-255 multiplicado por el brillo k."""
    glColor3f(color[0] / 255 * k, color[1] / 255 * k, color[2] / 255 * k)


def _cubo(ancho, alto, largo, color):
    """Cubo centrado en el origen. Ejes locales: x = largo (adelante), y = alto, z = ancho."""
    x, y, z = largo / 2, alto / 2, ancho / 2
    caras = (  # (brillo, cuatro vértices)
        (_ARRIBA, ((-x, y, -z), (-x, y, z), (x, y, z), (x, y, -z))),
        (_ABAJO, ((-x, -y, -z), (x, -y, -z), (x, -y, z), (-x, -y, z))),
        (_FRENTE, ((x, -y, -z), (x, y, -z), (x, y, z), (x, -y, z))),
        (_FRENTE, ((-x, -y, -z), (-x, -y, z), (-x, y, z), (-x, y, -z))),
        (_LADO, ((-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z))),
        (_LADO, ((-x, -y, -z), (-x, y, -z), (x, y, -z), (x, -y, -z))),
    )
    glBegin(GL_QUADS)
    for brillo, vertices in caras:
        _tono(color, brillo)
        for v in vertices:
            glVertex3f(*v)
    glEnd()


def _parte(pos, tam, color, giro=0.0):
    """Cubo en pos (x, y, z) con tamaño tam = (ancho, alto, largo), girado 'giro' grados en z."""
    glPushMatrix()
    glTranslatef(*pos)
    glRotatef(giro, 0, 0, 1)
    _cubo(tam[0], tam[1], tam[2], color)
    glPopMatrix()


def _pierna(z, angulo):
    """Pierna que cuelga de la cadera (y = 0.85) y se balancea hacia adelante y atrás."""
    glPushMatrix()
    glTranslatef(0, 0.85, z)
    glRotatef(angulo, 0, 0, 1)
    _parte((0, -0.425, 0), (0.22, 0.85, 0.22), _AZUL_OSCURO)
    _parte((0.05, -0.8, 0), (0.24, 0.1, 0.34), _NEGRO)      # bota
    glPopMatrix()


def _brazo(z, angulo, pistola):
    """Brazo que cuelga del hombro (y = 1.6). Con pistola apunta al frente."""
    glPushMatrix()
    glTranslatef(0, 1.6, z)
    glRotatef(angulo, 0, 0, 1)
    _parte((0, -0.3, 0), (0.16, 0.6, 0.16), _AZUL)
    _parte((0, -0.64, 0), (0.14, 0.12, 0.14), _PIEL)        # mano
    if pistola:
        _parte((0.1, -0.64, 0), (0.07, 0.12, 0.25), _NEGRO)  # pistola
    glPopMatrix()


def _exclamacion(t):
    """Signo '!' rojo flotante sobre la cabeza (cubos de sección cuadrada: se ve desde todo lado)."""
    glPushMatrix()
    glTranslatef(0, 2.35 + 0.05 * math.sin(t * 5), 0)
    glRotatef(t * 90, 0, 1, 0)
    _parte((0, 0.15, 0), (0.12, 0.34, 0.12), _ROJO)
    _parte((0, -0.12, 0), (0.12, 0.12, 0.12), _ROJO)
    glPopMatrix()


def dibujar_policia(policia, t):
    """En el mundo (cámara ya aplicada). Pies en (policia.x, 0, policia.z), mirando a
    policia.yaw; altura config.ALTURA_POLICIA, cabeza desde config.ALTURA_CABEZA.
    Camina si vive y no está en alerta; fogonazo si policia.destello > 0;
    si no vive, cae según policia.tiempo_caido y a los 2 s deja de dibujarse."""
    if not policia.vivo and policia.tiempo_caido >= 2.0:
        return

    glPushMatrix()
    glTranslatef(policia.x, 0, policia.z)
    glRotatef(-policia.yaw, 0, 1, 0)       # yaw 0 = +x, 90 = +z

    # Caída hacia atrás (el frente es +x), pivotando en los pies
    if not policia.vivo:
        glRotatef(90 * min(policia.tiempo_caido / 0.5, 1.0), 0, 0, 1)

    alerta = policia.vivo and policia.alerta
    caminando = policia.vivo and not policia.alerta
    swing = 30 * math.sin(t * 6 + policia.x + policia.z) if caminando else 0.0

    # Piernas (en oposición)
    _pierna(-0.12, swing)
    _pierna(0.12, -swing)

    # Torso, cinturón y placa dorada en el pecho
    _parte((0, 1.25, 0), (0.5, 0.8, 0.3), _AZUL)
    _parte((0, 0.88, 0), (0.52, 0.08, 0.32), _NEGRO)
    _parte((0.155, 1.4, 0.12), (0.1, 0.12, 0.02), _DORADO)

    # Brazos: con la pistola al frente si está alerta; si camina, se balancean
    if alerta:
        _brazo(-0.33, 90, True)
        _brazo(0.33, 90, False)
    else:
        _brazo(-0.33, -swing, False)
        _brazo(0.33, swing, False)

    # Cabeza (desde ALTURA_CABEZA) y gorra
    alto_cabeza = config.ALTURA_POLICIA - config.ALTURA_CABEZA
    _parte((0, config.ALTURA_CABEZA + alto_cabeza * 0.4, 0), (0.28, 0.3, 0.28), _PIEL)
    _parte((0, config.ALTURA_POLICIA - 0.05, 0), (0.32, 0.1, 0.32), _AZUL_OSCURO)
    _parte((0.17, config.ALTURA_POLICIA - 0.1, 0), (0.3, 0.03, 0.12), _NEGRO)   # visera

    if alerta:
        _exclamacion(t)

    # Fogonazo en la punta de la pistola
    if policia.vivo and policia.destello > 0:
        _parte((0.78, 1.6, -0.33), (0.2, 0.2, 0.2), _AMARILLO)
        _parte((0.78, 1.6, -0.33), (0.1, 0.1, 0.35), _DORADO)

    glPopMatrix()
    glColor3f(1, 1, 1)


def dibujar_pistola(retroceso, color, caminando_t=0.0):
    """La pistola y la mano abajo a la derecha, fija a la cámara. Llamar después de
    dibujar el mundo; limpia la profundidad y usa su propia MODELVIEW (la restaura).
    retroceso: 0 a 1 (1 = acaba de disparar, con fogonazo). color: de la manga del ladrón."""
    glClear(GL_DEPTH_BUFFER_BIT)           # el arma nunca se mete en las paredes
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()                       # la cámara mira hacia -z

    # Posición abajo a la derecha, balanceo al caminar y retroceso (sube y va atrás)
    glTranslatef(0.28 + 0.012 * math.sin(caminando_t),
                 -0.26 + 0.01 * abs(math.sin(caminando_t)) + 0.03 * retroceso,
                 -0.55 + 0.08 * retroceso)
    glRotatef(12 * retroceso, 1, 0, 0)     # el cañón se levanta un poco

    # Dentro de este bloque el cubo tiene: largo -> x, así que giramos 90 para que el
    # largo vaya hacia -z (adelante de la cámara)
    glRotatef(90, 0, 1, 0)
    _parte((0, 0, 0), (0.05, 0.07, 0.26), _NEGRO)                 # corredera
    _parte((-0.1, -0.08, 0), (0.045, 0.12, 0.06), _NEGRO, 15)     # empuñadura
    _parte((-0.1, -0.1, 0), (0.08, 0.1, 0.09), _PIEL)             # mano
    _parte((-0.12, -0.2, 0), (0.1, 0.18, 0.12), color)            # manga
    if retroceso > 0.6:                                           # fogonazo
        _parte((0.2, 0.0, 0), (0.06, 0.06, 0.06), _AMARILLO)
        _parte((0.2, 0.0, 0), (0.025, 0.025, 0.1), _DORADO)

    glPopMatrix()
    glColor3f(1, 1, 1)
