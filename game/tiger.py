"""El tigre suelto del zoológico. Sin pygame ni OpenGL."""
import math
import random

from game import config, level


class Tigre:
    """x, z, yaw (grados; 0 = +x, 90 = +z)
    vida: int     vivo: bool
    estado: "rondar" | "perseguir" | "atacar"
    zarpazo: float    segundos que dura la animación del ataque (>0 justo al golpear)
    tiempo_caido: float    segundos desde que cayó (0 si vive)
    radio, altura, altura_cabeza: para que shooting.disparo lo pueda alcanzar
    """

    def __init__(self, x, z):
        raise NotImplementedError

    def ve(self, x, z):
        """Vivo, a config.TIGRE_VISION metros o menos y sin pared en medio (huele: sin ángulo)."""
        raise NotImplementedError

    def actualizar(self, dt, x_jugador, z_jugador, azar=random.random):
        """Rondar: camina despacio por el zoológico sin chocar. Si ve al jugador: lo persigue
        a config.TIGRE_VELOCIDAD rodeando paredes. A config.TIGRE_ALCANCE metros o menos: ataca,
        un zarpazo cada config.TIGRE_SEGUNDOS_ENTRE_ZARPAZOS. Muerto: solo avanza tiempo_caido.
        Devuelve True si en este paso el zarpazo alcanzó al jugador."""
        raise NotImplementedError

    def recibir(self, en_cabeza):
        """Disparo: resta 2 a la cabeza y 1 al cuerpo. Al recibirlo se enfurece y persigue."""
        raise NotImplementedError
