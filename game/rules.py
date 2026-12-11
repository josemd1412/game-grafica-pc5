"""Reglas: balas, vida, ladrones, botín, tiempo, victoria y derrota. Sin pygame ni OpenGL."""
from game import config


class Reglas:
    """estado: "jugando" | "ganado" | "perdido"
    motivo: str, por qué se perdió ("" si no)
    tiempo: float, segundos restantes
    ladron: índice en config.LADRONES del ladrón actual (0, 1, 2)
    balas, vida: del ladrón actual
    tiene_botin: bool
    escenario: "banco" | "zoo". Pasa a "zoo" cuando el ladrón cruza el portón del zoológico.
    ladrones_restantes: int, incluye al actual (3 al empezar)
    Cuando la partida terminó, nada cambia.
    """

    def __init__(self):
        self.estado = "jugando"
        self.motivo = ""
        self.tiempo = config.TIEMPO_PARTIDA
        self.ladron = 0
        self.balas = config.BALAS_POR_LADRON
        self.vida = config.VIDA_LADRON
        self.tiene_botin = False
        self.escenario = "banco"
        self.ladrones_restantes = len(config.LADRONES)

    def _terminada(self):
        return self.estado != "jugando"

    def disparar(self):
        """Gasta una bala. False si no quedan o la partida terminó."""
        if self._terminada() or self.balas <= 0:
            return False
        self.balas -= 1
        return True

    def recibir_disparo(self):
        """Resta 1 de vida. Si llega a 0 el ladrón cae: entra el siguiente con balas y
        vida llenas (el botín se conserva); si no quedan, se pierde.
        Devuelve True si el ladrón cayó."""
        if self._terminada():
            return False
        self.vida -= 1
        if self.vida > 0:
            return False
        # El ladrón cayó
        self.ladrones_restantes -= 1
        if self.ladrones_restantes <= 0:
            self.estado = "perdido"
            self.motivo = "Cayeron los tres ladrones"
        else:
            self.ladron += 1
            self.balas = config.BALAS_POR_LADRON
            self.vida = config.VIDA_LADRON
        return True

    def tomar_botin(self):
        if self._terminada():
            return
        self.tiene_botin = True

    def entrar_zoo(self):
        """El ladrón cruzó el portón. Devuelve True la primera vez."""
        if self._terminada() or self.escenario == "zoo":
            return False
        self.escenario = "zoo"
        return True

    def llegar_salida(self):
        """La salida está al fondo del zoológico: gana si llega con el botín."""
        if self._terminada() or not self.tiene_botin:
            return
        self.estado = "ganado"

    def actualizar(self, dt):
        """Descuenta el tiempo; en 0 se pierde."""
        if self._terminada():
            return
        self.tiempo -= dt
        if self.tiempo <= 0:
            self.tiempo = 0.0
            self.estado = "perdido"
            self.motivo = "Se acabó el tiempo"
