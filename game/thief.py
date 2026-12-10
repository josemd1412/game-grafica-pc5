"""Los tres ladrones. No importa pygame ni OpenGL."""
import math

from game import config, level


class Ladron:
    """nombre, fuente, color, x, y, angulo (grados, ver transforms), a_salvo (bool)."""

    def __init__(self, nombre, fuente, color, x, y):
        self.nombre = nombre
        self.fuente = fuente
        self.color = color
        self.x = x
        self.y = y
        self.angulo = 0.0
        self.a_salvo = False

    def mover(self, dx, dy, dt):
        """dx, dy en {-1, 0, 1}. Mueve sin atravesar paredes (resbala por ellas) y gira."""
        if dx == 0 and dy == 0:
            return

        # Como y crece hacia abajo, 0 es derecha y 90 es abajo
        self.angulo = math.degrees(math.atan2(dy, dx)) % 360

        # Se normaliza para que en diagonal no vaya más rápido
        largo = math.hypot(dx, dy)
        paso = config.VELOCIDAD_LADRON * dt / largo

        # Un eje a la vez: si uno choca, el otro sigue y el ladrón resbala
        nueva_x = self.x + dx * paso
        if not level.choca(nueva_x, self.y, config.RADIO_PERSONAJE):
            self.x = nueva_x
        nueva_y = self.y + dy * paso
        if not level.choca(self.x, nueva_y, config.RADIO_PERSONAJE):
            self.y = nueva_y


def crear_ladrones():
    """Lista de 3 Ladron en el orden de config.LADRONES, en level.INICIOS."""
    ladrones = []
    for datos in config.LADRONES:
        x, y = level.INICIOS[datos["nombre"]]
        ladrones.append(Ladron(datos["nombre"], datos["fuente"], datos["color"], x, y))
    return ladrones
