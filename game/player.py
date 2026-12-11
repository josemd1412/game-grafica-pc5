"""El jugador en primera persona. No importa pygame ni OpenGL."""
import math

from game import config, level


class Jugador:
    """x, z (metros), yaw, pitch (grados; pitch positivo = mirar arriba).
    y: altura de los pies sobre el suelo (0 en el piso); vy: velocidad vertical al saltar.
    cuerpo: hacia dónde mira el cuerpo (grados). La cámara sigue a yaw; el cuerpo, como en GTA,
    se gira hacia donde camina, y al apuntar mira adonde mira la cámara."""

    def __init__(self, x=None, z=None, yaw=None):
        # Sin datos, aparece en el inicio del escenario ACTUAL (banco o zoológico).
        # Se lee aquí y no en la firma: los valores por defecto de Python se fijan una sola vez.
        self.x = level.INICIO[0] if x is None else x
        self.z = level.INICIO[1] if z is None else z
        self.yaw = level.YAW_INICIO if yaw is None else yaw
        self.pitch = 0.0
        self.y = 0.0
        self.vy = 0.0
        self.cuerpo = self.yaw

    def girar_cuerpo(self, adelante, lado, apuntando, dt):
        """Gira el cuerpo poco a poco (config.GIRO_CUERPO grados/s) hacia su objetivo:
        al apuntar, la dirección de la cámara; al caminar, la dirección del movimiento
        (W adelante, S hacia la cámara, A/D a los lados); quieto, no cambia."""
        if apuntando:
            objetivo = self.yaw
        elif adelante or lado:
            # Ángulo del movimiento respecto a la cámara: atan2(lado, adelante)
            objetivo = self.yaw + math.degrees(math.atan2(lado, adelante))
        else:
            return
        # Diferencia más corta entre los dos ángulos, entre -180 y 180
        diferencia = (objetivo - self.cuerpo + 180.0) % 360.0 - 180.0
        paso = config.GIRO_CUERPO * dt
        if abs(diferencia) <= paso:
            self.cuerpo = objetivo
        else:
            self.cuerpo += paso if diferencia > 0 else -paso

    def en_el_suelo(self):
        return self.y == 0.0

    def saltar(self):
        """Solo se puede saltar con los pies en el suelo (no hay doble salto)."""
        if self.en_el_suelo():
            self.vy = config.SALTO_VELOCIDAD

    def actualizar_salto(self, dt):
        """Movimiento vertical con gravedad (tiro vertical: v = v0 - g·t)."""
        if self.en_el_suelo() and self.vy <= 0:
            return
        self.vy -= config.GRAVEDAD * dt
        self.y += self.vy * dt
        if self.y <= 0.0:          # aterriza
            self.y = 0.0
            self.vy = 0.0

    def mirar(self, dx_raton, dy_raton):
        """Mouse a la derecha (dx>0) aumenta yaw; hacia abajo (dy>0) baja pitch.
        pitch se limita a [-80, 80]. Usa config.SENSIBILIDAD_RATON."""
        self.yaw += dx_raton * config.SENSIBILIDAD_RATON
        self.pitch -= dy_raton * config.SENSIBILIDAD_RATON
        # Limitar para no dar la vuelta mirando hacia arriba o abajo
        self.pitch = max(-80.0, min(80.0, self.pitch))

    def mover(self, adelante, lado, dt):
        """adelante, lado en {-1, 0, 1}; lado=1 es a la derecha.
        Frente = (cos yaw, sin yaw), derecha = (-sin yaw, cos yaw) en (x, z).
        La diagonal se normaliza. No atraviesa paredes: resbala (primero x, luego z)."""
        if adelante == 0 and lado == 0:
            return
        # Normalizar: en diagonal el vector (1, 1) mide 1.41, lo dejamos en 1
        largo = math.hypot(adelante, lado)
        adelante /= largo
        lado /= largo

        rad = math.radians(self.yaw)
        frente_x, frente_z = math.cos(rad), math.sin(rad)
        derecha_x, derecha_z = -math.sin(rad), math.cos(rad)

        paso = config.VELOCIDAD_JUGADOR * dt
        dx = (frente_x * adelante + derecha_x * lado) * paso
        dz = (frente_z * adelante + derecha_z * lado) * paso

        # Primero se intenta mover en x y luego en z; así resbala por las paredes
        if not level.choca(self.x + dx, self.z, config.RADIO_JUGADOR):
            self.x += dx
        if not level.choca(self.x, self.z + dz, config.RADIO_JUGADOR):
            self.z += dz
