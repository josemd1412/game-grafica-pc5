"""Mapa, paredes, colisiones y línea de vista. No importa pygame ni OpenGL.

MAPA: cada carácter es una casilla de config.CASILLA metros.
    '#' pared      '.' piso del banco      ',' calle
La columna es el eje x y la fila es el eje z.
"""
import math

from game import config

MAPA = [
    "###############",  # 0
    "#...#.....#...#",  # 1  bóveda al centro
    "#...#.....#...#",  # 2
    "#...#.....#...#",  # 3
    "#...###.###...#",  # 4  puerta de la bóveda
    "#.............#",  # 5
    "#..##.....##..#",  # 6  columnas
    "#..##.....##..#",  # 7
    "#.............#",  # 8  salón
    "#.....###.....#",  # 9
    "#.............#",  # 10
    "#..#.......#..#",  # 11
    "#.............#",  # 12 entrada: aquí empiezas
    "####..###..####",  # 13 puertas a la calle
    "#,,,,,,,,,,,,,#",  # 14
    "#,,,##,,,,,,,,#",  # 15
    "#,,,,,,,,##,,,#",  # 16
    "#,,,,,,,,,,,,,#",  # 17 furgoneta a la derecha
    "#,,,,,,,,,,,,,#",  # 18
    "###############",  # 19
]
COLUMNAS = len(MAPA[0])
FILAS = len(MAPA)
ANCHO = COLUMNAS * config.CASILLA    # metros en x
FONDO = FILAS * config.CASILLA       # metros en z


def centro(columna, fila):
    """Centro de una casilla en metros."""
    return ((columna + 0.5) * config.CASILLA, (fila + 0.5) * config.CASILLA)


INICIO = centro(7, 12)       # donde entra cada ladrón
YAW_INICIO = -125.0          # mirando al salón en diagonal (de frente hay una pared)
BOTIN = centro(7, 1)         # el diamante
SALIDA = centro(12, 17)      # la furgoneta
RUTAS = [                    # una patrulla por policía, se recorre en ciclo
    [centro(5, 8), centro(9, 8)],      # centro del salón, tapado desde la entrada por la pared de la fila 9
    [centro(11, 5), centro(3, 5)],
    [centro(2, 14), centro(12, 14)],
]


def es_pared(x, z):
    """True si el punto cae en una pared o fuera del mapa."""
    columna = math.floor(x / config.CASILLA)
    fila = math.floor(z / config.CASILLA)
    if not (0 <= columna < COLUMNAS and 0 <= fila < FILAS):
        return True
    return MAPA[fila][columna] == "#"


def choca(x, z, radio):
    """True si un círculo de ese radio toca una pared."""
    # Como el radio es menor que una casilla, basta mirar centro, lados y esquinas
    return any(es_pared(x + dx, z + dz)
               for dx in (-radio, 0, radio) for dz in (-radio, 0, radio))


def hay_linea_de_vista(origen, destino):
    """True si no hay pared entre dos puntos (x, z)."""
    dx, dz = destino[0] - origen[0], destino[1] - origen[1]
    pasos = max(1, int(math.hypot(dx, dz) / 0.1))
    return not any(es_pared(origen[0] + dx * i / pasos, origen[1] + dz * i / pasos)
                   for i in range(pasos + 1))


def cerca_botin(x, z):
    return math.hypot(x - BOTIN[0], z - BOTIN[1]) <= 2.0


def en_salida(x, z):
    return math.hypot(x - SALIDA[0], z - SALIDA[1]) <= 2.0
