"""Matrices 3x3 en coordenadas homogéneas para 2D (como en las semanas 10 y 11).

Los ángulos van en grados. 0 = mirando a la derecha. Como en pantalla la Y crece
hacia abajo, un ángulo positivo se ve girando en sentido horario: 90 = abajo.
"""


def rotacion(grados):
    """Devuelve una matriz numpy 3x3 de rotación."""
    raise NotImplementedError


def traslacion(x, y):
    """Devuelve una matriz numpy 3x3 de traslación."""
    raise NotImplementedError


def aplicar(matriz, punto):
    """Aplica la matriz a un punto (x, y) y devuelve una tupla (x, y) de float."""
    raise NotImplementedError
