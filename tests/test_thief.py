"""Pruebas de los ladrones."""
import math
import unittest

from game import config, level, thief

DT = 1 / config.FPS


def ladron_en(columna, fila):
    """Un ladrón puesto en el centro de una casilla."""
    mitad = config.CASILLA / 2
    return thief.Ladron("jason", "telefono", config.AMARILLO,
                        columna * config.CASILLA + mitad,
                        fila * config.CASILLA + mitad)


class TestMover(unittest.TestCase):
    def test_se_mueve_a_la_velocidad_correcta(self):
        ladron = ladron_en(3, 3)
        x, y = ladron.x, ladron.y
        ladron.mover(1, 0, 0.1)
        self.assertAlmostEqual(ladron.x, x + config.VELOCIDAD_LADRON * 0.1)
        self.assertAlmostEqual(ladron.y, y)

    def test_diagonal_no_es_mas_rapida(self):
        ladron = ladron_en(3, 3)
        x, y = ladron.x, ladron.y
        ladron.mover(1, 1, 0.1)
        self.assertAlmostEqual(math.hypot(ladron.x - x, ladron.y - y),
                               config.VELOCIDAD_LADRON * 0.1)

    def test_angulo(self):
        ladron = ladron_en(3, 3)
        casos = (((1, 0), 0), ((0, 1), 90), ((-1, 0), 180),
                 ((0, -1), 270), ((1, 1), 45))
        for (dx, dy), esperado in casos:
            ladron.mover(dx, dy, DT)
            self.assertAlmostEqual(ladron.angulo, esperado)

    def test_quieto_no_cambia_nada(self):
        ladron = ladron_en(3, 3)
        ladron.mover(0, 1, DT)
        antes = (ladron.x, ladron.y, ladron.angulo)
        ladron.mover(0, 0, DT)
        self.assertEqual((ladron.x, ladron.y, ladron.angulo), antes)

    def test_no_atraviesa_paredes(self):
        # Hacia cada lado, durante 5 segundos, nunca queda dentro de una pared
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ladron = ladron_en(2, 3)
            for _ in range(5 * config.FPS):
                ladron.mover(dx, dy, DT)
                self.assertFalse(level.choca(ladron.x, ladron.y,
                                             config.RADIO_PERSONAJE))

    def test_resbala_en_diagonal(self):
        # Pegado a la pared izquierda de la bóveda, yendo abajo a la izquierda
        ladron = ladron_en(1, 3)
        ladron.x = config.CASILLA + config.RADIO_PERSONAJE
        x, y = ladron.x, ladron.y
        ladron.mover(-1, 1, 0.1)
        self.assertEqual(ladron.x, x)
        self.assertGreater(ladron.y, y)

    def test_resbala_por_pared_horizontal(self):
        # Pegado a la pared de arriba, yendo arriba a la derecha
        ladron = ladron_en(3, 2)
        ladron.y = 2 * config.CASILLA + config.RADIO_PERSONAJE
        x, y = ladron.x, ladron.y
        ladron.mover(1, -1, 0.1)
        self.assertGreater(ladron.x, x)
        self.assertEqual(ladron.y, y)


class TestCrearLadrones(unittest.TestCase):
    def test_tres_en_orden_y_en_sus_inicios(self):
        ladrones = thief.crear_ladrones()
        self.assertEqual([l.nombre for l in ladrones], ["jason", "lucia", "cj"])
        for ladron, datos in zip(ladrones, config.LADRONES):
            self.assertEqual(ladron.fuente, datos["fuente"])
            self.assertEqual(ladron.color, datos["color"])
            self.assertEqual((ladron.x, ladron.y), level.INICIOS[ladron.nombre])
            self.assertFalse(ladron.a_salvo)


if __name__ == "__main__":
    unittest.main()
