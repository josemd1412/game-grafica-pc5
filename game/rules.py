"""Reglas: balas, vida, ladrones, botín, tiempo, victoria y derrota. Sin pygame ni OpenGL."""
from game import config


class Reglas:
    """estado: "jugando" | "ganado" | "perdido"
    motivo: str, por qué se perdió ("" si no)
    tiempo: float, segundos restantes
    ladron: índice en config.LADRONES del ladrón actual (0, 1, 2)
    balas, vida: del ladrón actual
    tiene_botin: bool
    ladrones_restantes: int, incluye al actual (3 al empezar)
    Cuando la partida terminó, nada cambia.
    """

    def __init__(self):
        raise NotImplementedError

    def disparar(self):
        """Gasta una bala. False si no quedan o la partida terminó."""
        raise NotImplementedError

    def recibir_disparo(self):
        """Resta 1 de vida. Si llega a 0 el ladrón cae: entra el siguiente con balas y
        vida llenas (el botín se conserva); si no quedan, se pierde.
        Devuelve True si el ladrón cayó."""
        raise NotImplementedError

    def tomar_botin(self):
        raise NotImplementedError

    def llegar_salida(self):
        """Gana solo si tiene el botín."""
        raise NotImplementedError

    def actualizar(self, dt):
        """Descuenta el tiempo; en 0 se pierde."""
        raise NotImplementedError
