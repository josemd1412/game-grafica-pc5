"""Policías: patrulla, visión, disparo y vida. Sin pygame ni OpenGL."""
import math
import random

from game import config, level

DURACION_DESTELLO = 0.15     # segundos que se ve el fogonazo


class Policia:
    """x, z, yaw (grados)
    vida: int      vivo: bool
    alerta: bool          True mientras ve al jugador
    destello: float       segundos que queda visible el fogonazo (>0 justo al disparar)
    tiempo_caido: float   segundos desde que fue eliminado (0 si vive); para animar la caída
    """

    def __init__(self, ruta):
        """ruta: lista de (x, z) en ciclo. Empieza en el primer punto, mirando al segundo."""
        self.ruta = ruta
        self.x, self.z = ruta[0]
        self.objetivo = 1 % len(ruta)          # índice del punto al que camina
        self.yaw = self._yaw_hacia(*ruta[self.objetivo])
        self.vida = config.VIDA_POLICIA
        self.vivo = True
        self.alerta = False
        self.destello = 0.0
        self.tiempo_caido = 0.0
        self.tiempo_viendo = 0.0               # cuánto lleva viendo al jugador
        self.enfriamiento = 0.0                # espera hasta el próximo disparo
        self.avisado = False                   # le dispararon y debe girarse

    def _yaw_hacia(self, x, z):
        """Ángulo en grados desde el policía hasta el punto (x, z)."""
        return math.degrees(math.atan2(z - self.z, x - self.x))

    def ve(self, x, z):
        """Vivo, distancia <= VISION_DISTANCIA, dentro de VISION_ANGULO y sin pared."""
        if not self.vivo:
            return False
        if math.hypot(x - self.x, z - self.z) > config.VISION_DISTANCIA:
            return False
        # Diferencia de ángulo normalizada a [-180, 180]
        diferencia = (self._yaw_hacia(x, z) - self.yaw + 180) % 360 - 180
        if abs(diferencia) > config.VISION_ANGULO / 2:
            return False
        return level.hay_linea_de_vista((self.x, self.z), (x, z))

    def actualizar(self, dt, x_jugador, z_jugador, azar=random.random):
        """Si ve al jugador: se detiene, lo mira y, tras SEGUNDOS_PARA_REACCIONAR, dispara
        cada SEGUNDOS_ENTRE_DISPAROS; acierta si azar() < PRECISION_POLICIA.
        Si no lo ve: patrulla. Muerto: solo avanza tiempo_caido.
        Devuelve True si en este paso acertó un disparo al jugador."""
        if not self.vivo:
            self.tiempo_caido += dt
            return False

        self.destello = max(0.0, self.destello - dt)
        self.enfriamiento = max(0.0, self.enfriamiento - dt)

        # Si le dispararon, se gira hacia el jugador antes de mirar
        if self.avisado:
            self.yaw = self._yaw_hacia(x_jugador, z_jugador)
            self.avisado = False

        self.alerta = self.ve(x_jugador, z_jugador)
        if not self.alerta:
            self.tiempo_viendo = 0.0
            self._patrullar(dt)
            return False

        # Ve al jugador: lo mira y espera a reaccionar
        self.yaw = self._yaw_hacia(x_jugador, z_jugador)
        self.tiempo_viendo += dt
        if self.tiempo_viendo >= config.SEGUNDOS_PARA_REACCIONAR and self.enfriamiento <= 0:
            self.enfriamiento = config.SEGUNDOS_ENTRE_DISPAROS
            self.destello = DURACION_DESTELLO
            return azar() < config.PRECISION_POLICIA
        return False

    def _patrullar(self, dt):
        """Camina hacia el punto actual de la ruta; al llegar pasa al siguiente."""
        meta = self.ruta[self.objetivo]
        distancia = math.hypot(meta[0] - self.x, meta[1] - self.z)
        paso = config.VELOCIDAD_POLICIA * dt
        if distancia <= paso:
            self.x, self.z = meta
            self.objetivo = (self.objetivo + 1) % len(self.ruta)
            meta = self.ruta[self.objetivo]
        else:
            self.x += (meta[0] - self.x) / distancia * paso
            self.z += (meta[1] - self.z) / distancia * paso
        self.yaw = self._yaw_hacia(*meta)

    def recibir(self, en_cabeza):
        """Disparo recibido: a la cabeza muere; al cuerpo pierde 1 de vida.
        Si sobrevive, se gira hacia quien disparó en el próximo paso (queda alertado)."""
        if not self.vivo:
            return
        self.vida = 0 if en_cabeza else self.vida - 1
        if self.vida <= 0:
            self.vida = 0
            self.vivo = False
            self.alerta = False
            self.tiempo_caido = 0.0
        else:
            self.avisado = True


def crear_policias():
    """Un Policia por cada ruta de level.RUTAS."""
    return [Policia(ruta) for ruta in level.RUTAS]
