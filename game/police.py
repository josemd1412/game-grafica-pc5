"""Policías: patrulla, visión, disparo y vida. Sin pygame ni OpenGL."""
import random

from game import config, level


class Policia:
    """x, z, yaw (grados)
    vida: int      vivo: bool
    alerta: bool          True mientras ve al jugador
    destello: float       segundos que queda visible el fogonazo (>0 justo al disparar)
    tiempo_caido: float   segundos desde que fue eliminado (0 si vive); para animar la caída
    """

    def __init__(self, ruta):
        """ruta: lista de (x, z) en ciclo. Empieza en el primer punto, mirando al segundo."""
        raise NotImplementedError

    def ve(self, x, z):
        """Vivo, distancia <= VISION_DISTANCIA, dentro de VISION_ANGULO y sin pared."""
        raise NotImplementedError

    def actualizar(self, dt, x_jugador, z_jugador, azar=random.random):
        """Si ve al jugador: se detiene, lo mira y, tras SEGUNDOS_PARA_REACCIONAR, dispara
        cada SEGUNDOS_ENTRE_DISPAROS; acierta si azar() < PRECISION_POLICIA.
        Si no lo ve: patrulla. Muerto: solo avanza tiempo_caido.
        Devuelve True si en este paso acertó un disparo al jugador."""
        raise NotImplementedError

    def recibir(self, en_cabeza):
        """Disparo recibido: a la cabeza muere; al cuerpo pierde 1 de vida.
        Si sobrevive, se gira hacia quien disparó en el próximo paso (queda alertado)."""
        raise NotImplementedError


def crear_policias():
    """Un Policia por cada ruta de level.RUTAS."""
    raise NotImplementedError
