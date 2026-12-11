import math
import unittest

from game import config, level
from game.player import Jugador
from game.shooting import frente
from render.camera import posicion_tercera


def direccion(ojo, objetivo):
    """Vector unitario de ojo a objetivo."""
    v = [objetivo[i] - ojo[i] for i in range(3)]
    largo = math.sqrt(sum(c * c for c in v))
    return [c / largo for c in v]


class TestCamara(unittest.TestCase):
    def setUp(self):
        # Centro del salón (fila 10): espacio libre alrededor
        x, z = level.centro(7, 10)
        self.j = Jugador(x, z, 0.0)

    def test_detras_y_a_la_derecha(self):
        # yaw 0 mira a +x: detrás es -x y la derecha es +z
        ojo, _ = posicion_tercera(self.j, False)
        self.assertAlmostEqual(ojo[0], self.j.x - config.DISTANCIA_CAMARA, places=5)
        self.assertAlmostEqual(ojo[2], self.j.z + config.LADO_CAMARA, places=5)
        self.assertAlmostEqual(ojo[1], config.ALTURA_PIVOTE, places=5)

    def test_detras_segun_yaw(self):
        # yaw 90 mira a +z: detrás es -z y la derecha es -x
        # (en la entrada, fila 12, para que detrás no esté la pared de la fila 9)
        x, z = level.centro(7, 12)
        j = Jugador(x, z, 90.0)
        ojo, _ = posicion_tercera(j, False)
        self.assertAlmostEqual(ojo[2], j.z - config.DISTANCIA_CAMARA, places=5)
        self.assertAlmostEqual(ojo[0], j.x - config.LADO_CAMARA, places=5)

    def test_pitch_orbita(self):
        # Mirar arriba baja la cámara; mirar abajo la sube
        self.j.pitch = 20.0
        self.assertLess(posicion_tercera(self.j, False)[0][1], config.ALTURA_PIVOTE)
        self.j.pitch = -20.0
        self.assertGreater(posicion_tercera(self.j, False)[0][1], config.ALTURA_PIVOTE)

    def test_apuntando_mas_cerca(self):
        lejos, _ = posicion_tercera(self.j, False)
        cerca, _ = posicion_tercera(self.j, True)
        d_lejos = math.hypot(lejos[0] - self.j.x, lejos[2] - self.j.z)
        d_cerca = math.hypot(cerca[0] - self.j.x, cerca[2] - self.j.z)
        self.assertLess(d_cerca, d_lejos)

    def test_pared_acerca_sin_atravesar(self):
        # Junto a la pared oeste (columna 0 acaba en x = 2) mirando a +x
        x, z = level.centro(1, 10)
        j = Jugador(x, z, 0.0)
        ojo, _ = posicion_tercera(j, False)
        self.assertFalse(level.es_pared(ojo[0], ojo[2]))
        self.assertGreaterEqual(ojo[0], config.CASILLA + config.MARGEN_CAMARA - 0.06)
        self.assertLess(j.x - ojo[0], config.DISTANCIA_CAMARA)

    def test_nunca_dentro_de_pared(self):
        # En muchos puntos y direcciones, la cámara nunca queda en una pared
        for fila, texto in enumerate(level.MAPA):
            for columna, c in enumerate(texto):
                if c in "#P":           # paredes y el portón (cerrado al empezar)
                    continue
                x, z = level.centro(columna, fila)
                for yaw in range(0, 360, 45):
                    for pitch in (-80.0, 0.0, 80.0):
                        j = Jugador(x, z, float(yaw))
                        j.pitch = pitch
                        ojo, _ = posicion_tercera(j, False)
                        self.assertFalse(level.es_pared(ojo[0], ojo[2]))
                        self.assertGreater(ojo[1], 0.0)
                        self.assertLess(ojo[1], config.ALTURA_PARED)

    def test_direccion_coincide_con_mirada(self):
        for yaw, pitch in ((0, 0), (37, 12), (-125, -30), (200, 60)):
            self.j.yaw, self.j.pitch = float(yaw), float(pitch)
            for apuntando in (False, True):
                ojo, objetivo = posicion_tercera(self.j, apuntando)
                for a, b in zip(direccion(ojo, objetivo), frente(yaw, pitch)):
                    self.assertAlmostEqual(a, b, places=6)


if __name__ == "__main__":
    unittest.main()
