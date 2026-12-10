"""Policías: patrulla y cono de visión. No importa pygame ni OpenGL."""
from game import config, level, transforms


class Policia:
    """x, y, angulo (grados, ver transforms)."""

    def __init__(self, ruta):
        """ruta: lista de (x, y) que se recorre en ciclo. Empieza en el primer punto."""
        raise NotImplementedError

    def actualizar(self, dt):
        """Avanza por la ruta y mira hacia donde camina."""
        raise NotImplementedError

    def cono(self):
        """Vértices para un triangle fan: primero (x, y) del policía y luego
        config.CONO_RAYOS puntas. Cada rayo se detiene en las paredes."""
        raise NotImplementedError

    def ve(self, x, y):
        """True si (x, y) está a distancia, dentro del ángulo y sin pared en medio."""
        raise NotImplementedError


def crear_policias():
    """Un Policia por cada ruta de level.RUTAS."""
    raise NotImplementedError
