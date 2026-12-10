"""Los tres ladrones. No importa pygame ni OpenGL."""
from game import config, level


class Ladron:
    """nombre, fuente, color, x, y, angulo (grados, ver transforms), a_salvo (bool)."""

    def __init__(self, nombre, fuente, color, x, y):
        raise NotImplementedError

    def mover(self, dx, dy, dt):
        """dx, dy en {-1, 0, 1}. Mueve sin atravesar paredes (resbala por ellas) y gira."""
        raise NotImplementedError


def crear_ladrones():
    """Lista de 3 Ladron en el orden de config.LADRONES, en level.INICIOS."""
    raise NotImplementedError
