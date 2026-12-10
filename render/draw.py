"""Formas básicas. Requiere canvas.iniciar_ventana() antes."""
import math

from OpenGL.GL import *

from game import config, level

# Cuántos lados usamos para aproximar un círculo.
LADOS_CIRCULO = 32
# Grosor en píxeles del contorno de las paredes.
BORDE = 3


def _color(color, alfa):
    """Fija el color actual; pasa de 0-255 a 0-1."""
    r, g, b = color
    glColor4f(r / 255, g / 255, b / 255, alfa)


def rect(x, y, ancho, alto, color, alfa=1.0):
    """Rectángulo relleno; (x, y) es la esquina superior izquierda."""
    _color(color, alfa)
    glBegin(GL_QUADS)
    glVertex2f(x, y)
    glVertex2f(x + ancho, y)
    glVertex2f(x + ancho, y + alto)
    glVertex2f(x, y + alto)
    glEnd()


def abanico(vertices, color, alfa=1.0):
    """GL_TRIANGLE_FAN con la lista de (x, y); el primero es el centro."""
    _color(color, alfa)
    glBegin(GL_TRIANGLE_FAN)
    for x, y in vertices:
        glVertex2f(x, y)
    glEnd()


def circulo(x, y, radio, color, alfa=1.0):
    """Círculo relleno con centro en (x, y)."""
    vertices = [(x, y)]
    # Un punto más que los lados, para que el último cierre el círculo.
    for i in range(LADOS_CIRCULO + 1):
        angulo = 2 * math.pi * i / LADOS_CIRCULO
        vertices.append((x + radio * math.cos(angulo), y + radio * math.sin(angulo)))
    abanico(vertices, color, alfa)


def sprite(textura, x, y, angulo, tam, alfa=1.0):
    """Dibuja la textura centrada en (x, y), de tam x tam píxeles, girada `angulo`
    grados (0 = la imagen tal cual, mirando a la derecha; 90 = mirando abajo).
    Con alfa menor que 1 se ve tenue."""
    mitad = tam / 2

    glEnable(GL_TEXTURE_2D)
    glBindTexture(GL_TEXTURE_2D, textura)
    # Blanco: la textura se ve con sus colores originales.
    glColor4f(1.0, 1.0, 1.0, alfa)

    glPushMatrix()
    # Primero se gira alrededor del (0, 0) y luego se lleva a (x, y).
    # (OpenGL aplica las transformaciones en orden inverso al escrito.)
    glTranslatef(x, y, 0)
    glRotatef(angulo, 0, 0, 1)

    # La textura se carga volteada, como en la semana 12:
    # la coordenada t = 1 es la parte de ARRIBA de la imagen.
    glBegin(GL_QUADS)
    glTexCoord2f(0, 1)
    glVertex2f(-mitad, -mitad)   # arriba izquierda
    glTexCoord2f(1, 1)
    glVertex2f(mitad, -mitad)    # arriba derecha
    glTexCoord2f(1, 0)
    glVertex2f(mitad, mitad)     # abajo derecha
    glTexCoord2f(0, 0)
    glVertex2f(-mitad, mitad)    # abajo izquierda
    glEnd()

    glPopMatrix()
    # Se desactiva para que las formas siguientes no salgan con textura.
    glDisable(GL_TEXTURE_2D)


def _es_muro(columna, fila):
    """True si esa casilla es pared. Fuera del mapa cuenta como pared."""
    if 0 <= fila < len(level.MAPA) and 0 <= columna < len(level.MAPA[fila]):
        return level.MAPA[fila][columna] == "#"
    return True


def _piso(x, y, columna, fila, simbolo):
    """Una casilla del banco ('.') o de la calle (cualquier otra)."""
    c = config.CASILLA
    if simbolo == ".":
        rect(x, y, c, c, config.PISO_BANCO)
        # Baldosas: una de cada dos un poco más clara.
        if (columna + fila) % 2 == 0:
            rect(x, y, c, c, config.BLANCO, 0.03)
    else:
        rect(x, y, c, c, config.CALLE)
        # Puntos tenues que dan textura de asfalto.
        rect(x + c / 2 - 1, y + c / 2 - 1, 2, 2, config.BLANCO, 0.12)


def _pared(x, y, columna, fila):
    """Una casilla de pared, con contorno de neón solo donde toca el piso."""
    c = config.CASILLA
    rect(x, y, c, c, config.PARED)
    if not _es_muro(columna, fila - 1):   # borde de arriba
        rect(x, y, c, BORDE, config.ROSA)
    if not _es_muro(columna, fila + 1):   # borde de abajo
        rect(x, y + c - BORDE, c, BORDE, config.ROSA)
    if not _es_muro(columna - 1, fila):   # borde izquierdo
        rect(x, y, BORDE, c, config.ROSA)
    if not _es_muro(columna + 1, fila):   # borde derecho
        rect(x + c - BORDE, y, BORDE, c, config.ROSA)


def mapa():
    """Dibuja level.MAPA con los colores de config."""
    c = config.CASILLA
    for fila, texto in enumerate(level.MAPA):
        for columna, simbolo in enumerate(texto):
            x = columna * c
            y = fila * c
            if simbolo == "#":
                _pared(x, y, columna, fila)
            else:
                _piso(x, y, columna, fila, simbolo)
