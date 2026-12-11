"""El jugador en primera persona. No importa pygame ni OpenGL."""
from game import config, level


class Jugador:
    """x, z (metros), yaw, pitch (grados; pitch positivo = mirar arriba)."""

    def __init__(self, x=level.INICIO[0], z=level.INICIO[1], yaw=level.YAW_INICIO):
        raise NotImplementedError

    def mirar(self, dx_raton, dy_raton):
        """Mouse a la derecha (dx>0) aumenta yaw; hacia abajo (dy>0) baja pitch.
        pitch se limita a [-80, 80]. Usa config.SENSIBILIDAD_RATON."""
        raise NotImplementedError

    def mover(self, adelante, lado, dt):
        """adelante, lado en {-1, 0, 1}; lado=1 es a la derecha.
        Frente = (cos yaw, sin yaw), derecha = (-sin yaw, cos yaw) en (x, z).
        La diagonal se normaliza. No atraviesa paredes: resbala (primero x, luego z)."""
        raise NotImplementedError
