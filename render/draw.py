"""Formas básicas. Requiere canvas.iniciar_ventana() antes."""
from game import config, level


def rect(x, y, ancho, alto, color, alfa=1.0):
    """Rectángulo relleno; (x, y) es la esquina superior izquierda."""
    raise NotImplementedError


def abanico(vertices, color, alfa=1.0):
    """GL_TRIANGLE_FAN con la lista de (x, y); el primero es el centro."""
    raise NotImplementedError


def circulo(x, y, radio, color, alfa=1.0):
    """Círculo relleno con centro en (x, y)."""
    raise NotImplementedError


def sprite(textura, x, y, angulo, tam):
    """Dibuja la textura centrada en (x, y), de tam x tam píxeles, girada `angulo`
    grados (0 = la imagen tal cual, mirando a la derecha; 90 = mirando abajo)."""
    raise NotImplementedError


def mapa():
    """Dibuja level.MAPA con los colores de config."""
    raise NotImplementedError
