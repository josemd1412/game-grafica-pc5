"""Texto: se renderiza con pygame.font y se dibuja como textura."""
import pygame
from OpenGL.GL import *

from render import textures

# En algunas instalaciones (p. ej. pygame 2.6.1 con Python 3.14, compilado sin
# SDL_ttf) pygame.font no se puede importar. En ese caso usamos el motor
# FreeType que trae pygame, con la misma fuente por defecto.
try:
    import pygame.font
    HAY_FONT = True
except ImportError:
    from pygame import _freetype
    HAY_FONT = False

# Máximo de textos guardados. El reloj crea textos nuevos todo el tiempo,
# así que al pasar el límite se borra el que lleva más tiempo sin usarse.
MAX_TEXTOS = 200

# Fuentes ya creadas: tam -> pygame.font.Font
_fuentes = {}
# Textos ya convertidos: (texto, tam, color) -> (textura, ancho, alto).
# El diccionario recuerda el orden: el primero es el usado hace más tiempo.
_cache = {}


def _fuente(tam):
    """La fuente por defecto de pygame (está en cualquier computadora)."""
    if tam not in _fuentes:
        if HAY_FONT:
            pygame.font.init()
            _fuentes[tam] = pygame.font.Font(None, tam)
        else:
            _freetype.init()
            # 0.6875 es el factor que usa pygame para que `tam` se vea del
            # mismo tamaño que con pygame.font.
            resolucion = int(_freetype.get_default_resolution() * 0.6875)
            fuente = _freetype.Font(None, tam, resolution=resolucion)
            fuente.origin = True
            fuente.pad = True   # todos los textos de un tamaño miden igual de alto
            _fuentes[tam] = fuente
    return _fuentes[tam]


def _renderizar(texto, tam, color):
    """Superficie de pygame con el texto suavizado y el fondo transparente."""
    if HAY_FONT:
        return _fuente(tam).render(texto, True, color)
    # FreeType devuelve (superficie, rectángulo); solo usamos la superficie.
    return _fuente(tam).render(texto, color)[0]


def _textura(texto, tam, color):
    """Devuelve (textura, ancho, alto) del texto, creándola solo si hace falta."""
    clave = (texto, tam, tuple(color))
    if clave in _cache:
        # Se saca para volver a meterlo al final (recién usado).
        datos = _cache.pop(clave)
    else:
        if len(_cache) >= MAX_TEXTOS:
            mas_viejo = next(iter(_cache))
            textura_vieja = _cache.pop(mas_viejo)[0]
            glDeleteTextures([textura_vieja])
        imagen = _renderizar(texto, tam, color)
        datos = (textures.subir(imagen), imagen.get_width(), imagen.get_height())
    _cache[clave] = datos
    return datos


def escribir(texto, x, y, tam, color, centrado=False):
    """Escribe el texto con la esquina superior izquierda en (x, y).
    Con centrado=True, (x, y) es el centro del texto."""
    if not texto:
        return
    textura, ancho, alto = _textura(texto, tam, color)
    if centrado:
        x -= ancho / 2
        y -= alto / 2
    # Píxeles enteros: así las letras no salen borrosas.
    x = round(x)
    y = round(y)

    glEnable(GL_TEXTURE_2D)
    glBindTexture(GL_TEXTURE_2D, textura)
    # Blanco: la textura ya tiene el color del texto.
    glColor4f(1.0, 1.0, 1.0, 1.0)
    # La textura está volteada: t = 1 es la parte de arriba.
    glBegin(GL_QUADS)
    glTexCoord2f(0, 1)
    glVertex2f(x, y)
    glTexCoord2f(1, 1)
    glVertex2f(x + ancho, y)
    glTexCoord2f(1, 0)
    glVertex2f(x + ancho, y + alto)
    glTexCoord2f(0, 0)
    glVertex2f(x, y + alto)
    glEnd()
    # El color queda en blanco y las texturas desactivadas.
    glDisable(GL_TEXTURE_2D)
