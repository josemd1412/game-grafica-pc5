"""Matrices 3x3 en coordenadas homogéneas para 2D (como en las semanas 10 y 11).

Los ángulos van en grados. 0 = mirando a la derecha. Como en pantalla la Y crece
hacia abajo, un ángulo positivo se ve girando en sentido horario: 90 = abajo.

Un punto (x, y) se escribe como el vector columna (x, y, 1). Ese 1 extra permite
que la traslación también sea una multiplicación de matrices, y así podemos
combinar transformaciones con el operador @. En A @ B primero se aplica B.
"""

from math import cos, sin, radians

import numpy as np


def rotacion(grados):
    """Devuelve una matriz numpy 3x3 de rotación."""
    # cos() y sin() trabajan en radianes
    c = cos(radians(grados))
    s = sin(radians(grados))
    # Es la rotación en Z de clase, sin la fila y columna de z.
    # Rota alrededor del origen (0, 0).
    return np.array([[c, -s, 0],
                     [s,  c, 0],
                     [0,  0, 1]], dtype=float)


def traslacion(x, y):
    """Devuelve una matriz numpy 3x3 de traslación."""
    # El desplazamiento va en la última columna
    return np.array([[1, 0, x],
                     [0, 1, y],
                     [0, 0, 1]], dtype=float)


def aplicar(matriz, punto):
    """Aplica la matriz a un punto (x, y) y devuelve una tupla (x, y) de float."""
    x, y = punto
    # Multiplicamos la matriz por el punto en coordenadas homogéneas
    resultado = matriz @ np.array([x, y, 1], dtype=float)
    # Descartamos el 1 final y convertimos a float normal de Python
    return float(resultado[0]), float(resultado[1])
