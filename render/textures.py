"""Carga de imágenes como texturas OpenGL (como en la semana 12)."""
import pygame
from OpenGL.GL import *

# Texturas ya cargadas: ruta -> id de textura.
_cache = {}


def subir(superficie):
    """Sube una superficie de pygame a OpenGL y devuelve el id de textura nuevo."""
    ancho, alto = superficie.get_size()
    # Como en la semana 12: el 1 voltea las filas (draw.sprite lo supone así).
    datos = pygame.image.tostring(superficie, "RGBA", 1)

    textura = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, textura)
    # Filtro lineal al achicar y al agrandar; no usamos mipmaps.
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    # Sin repetir: así un borde de la imagen no se asoma por el lado contrario.
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, ancho, alto, 0, GL_RGBA, GL_UNSIGNED_BYTE, datos)
    return textura


def cargar(ruta):
    """Carga un PNG con transparencia y devuelve el id de textura. Guarda en caché."""
    if ruta not in _cache:
        _cache[ruta] = subir(pygame.image.load(ruta))
    return _cache[ruta]
