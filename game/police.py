"""Policías: patrulla y cono de visión. No importa pygame ni OpenGL."""
import math

from game import config, level, transforms

PASO_RAYO = 2.0   # cuánto avanza un rayo del cono en cada intento, en píxeles


class Policia:
    """x, y, angulo (grados, ver transforms)."""

    def __init__(self, ruta):
        """ruta: lista de (x, y) que se recorre en ciclo. Empieza en el primer punto."""
        self.ruta = list(ruta)
        self.x, self.y = self.ruta[0]
        self.destino = 1 % len(self.ruta)   # índice del punto al que va
        self.angulo = 0.0
        self._mirar_al_destino()

    def _mirar_al_destino(self):
        """Gira para quedar mirando al punto al que va."""
        dx = self.ruta[self.destino][0] - self.x
        dy = self.ruta[self.destino][1] - self.y
        if dx != 0 or dy != 0:
            # atan2 da el ángulo de la flecha (dx, dy)
            self.angulo = math.degrees(math.atan2(dy, dx))

    def actualizar(self, dt):
        """Avanza por la ruta y mira hacia donde camina."""
        self._mirar_al_destino()
        px, py = self.ruta[self.destino]
        distancia = math.hypot(px - self.x, py - self.y)
        paso = config.VELOCIDAD_POLICIA * dt

        if paso >= distancia:
            # Llega: se queda justo en el punto (sin pasarse) y elige el siguiente.
            # El % hace que después del último punto vuelva al primero.
            self.x, self.y = px, py
            self.destino = (self.destino + 1) % len(self.ruta)
        else:
            # Avanza la fracción del camino que le toca en este instante
            self.x += (px - self.x) * paso / distancia
            self.y += (py - self.y) * paso / distancia

    def cono(self):
        """Vértices para un triangle fan: primero (x, y) del policía y luego
        config.CONO_RAYOS puntas. Cada rayo se detiene en las paredes."""
        vertices = [(self.x, self.y)]
        mitad = config.CONO_ANGULO / 2
        # Entre N rayos hay N - 1 separaciones iguales
        separacion = config.CONO_ANGULO / (config.CONO_RAYOS - 1)
        for i in range(config.CONO_RAYOS):
            angulo_rayo = self.angulo - mitad + i * separacion
            # La dirección (1, 0) girada da la dirección del rayo (largo 1)
            direccion = transforms.aplicar(transforms.rotacion(angulo_rayo), (1, 0))
            vertices.append(self._lanzar_rayo(direccion))
        return vertices

    def _lanzar_rayo(self, direccion):
        """Avanza poco a poco y devuelve el último punto libre del rayo."""
        dx, dy = direccion
        punta = (self.x, self.y)
        largo = 0.0
        while largo < config.CONO_RADIO:
            largo = min(largo + PASO_RAYO, config.CONO_RADIO)
            x = self.x + dx * largo
            y = self.y + dy * largo
            if level.es_pared(x, y):
                break
            punta = (x, y)
        return punta

    def ve(self, x, y):
        """True si (x, y) está a distancia, dentro del ángulo y sin pared en medio."""
        dx = x - self.x
        dy = y - self.y
        distancia = math.hypot(dx, dy)

        # 1. Distancia
        if distancia > config.CONO_RADIO:
            return False

        # 2. Ángulo. El producto punto de dos vectores de largo 1 es el coseno
        # del ángulo entre ellos: mientras más grande el coseno, menor el ángulo.
        if distancia > 0:
            mx, my = transforms.aplicar(transforms.rotacion(self.angulo), (1, 0))
            coseno = (mx * dx + my * dy) / distancia
            if coseno < math.cos(math.radians(config.CONO_ANGULO / 2)):
                return False

        # 3. Paredes
        return level.hay_linea_de_vista((self.x, self.y), (x, y))


def crear_policias():
    """Un Policia por cada ruta de level.RUTAS."""
    return [Policia(ruta) for ruta in level.RUTAS]
