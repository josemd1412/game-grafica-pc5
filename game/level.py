"""Mapa, paredes y colisiones. No importa pygame ni OpenGL.

MAPA: FILAS cadenas de COLUMNAS caracteres.
    '#' pared      '.' piso del banco      ',' calle
Las 2 primeras filas son pared porque la barra de estado las tapa.
Todas las posiciones son (x, y) en píxeles, con (0, 0) arriba a la izquierda.
"""
from game import config

# Provisional: solo bordes. La tarea T02 dibuja el mapa real.
MAPA = (
    ["#" * config.COLUMNAS] * 2
    + ["#" + "." * (config.COLUMNAS - 2) + "#"] * (config.FILAS - 3)
    + ["#" * config.COLUMNAS]
)

PUNTOS = {}      # fuente -> (x, y): "telefono", "vehiculo", "computadora"
INICIOS = {}     # nombre del ladrón -> (x, y): "jason", "lucia", "cj"
RUTAS = []       # 3 rutas de policía; cada una es una lista de (x, y) que se recorre en ciclo
SALIDA = (0, 0)  # centro de la salida, en la calle
SIRENAS = []     # lista de (x, y) de las luces de patrulla, en la calle


def es_pared(x, y):
    """True si el píxel (x, y) cae en una pared o fuera del mapa."""
    raise NotImplementedError


def choca(x, y, radio):
    """True si un círculo de ese radio con centro en (x, y) toca una pared."""
    raise NotImplementedError


def punto_en(x, y):
    """Devuelve la fuente cuyo punto de mentira está al alcance, o None."""
    raise NotImplementedError


def en_salida(x, y):
    """True si (x, y) está sobre la salida."""
    raise NotImplementedError


def hay_linea_de_vista(origen, destino):
    """True si no hay ninguna pared entre los dos puntos."""
    raise NotImplementedError
