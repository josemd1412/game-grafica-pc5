"""Pruebas de las matrices de transformación 2D."""

import unittest

from game.transforms import aplicar, rotacion, traslacion


class TestTransforms(unittest.TestCase):

    def assertPunto(self, obtenido, esperado):
        # Comparamos con tolerancia porque cos(90) no da exactamente 0
        self.assertAlmostEqual(obtenido[0], esperado[0])
        self.assertAlmostEqual(obtenido[1], esperado[1])

    def test_matrices_son_3x3(self):
        self.assertEqual(rotacion(30).shape, (3, 3))
        self.assertEqual(traslacion(1, 2).shape, (3, 3))

    def test_aplicar_devuelve_tupla_de_float(self):
        punto = aplicar(traslacion(1, 2), (3, 4))
        self.assertIsInstance(punto, tuple)
        self.assertEqual(len(punto), 2)
        for valor in punto:
            self.assertIs(type(valor), float)

    def test_rotar_90_grados(self):
        # Con la Y hacia abajo, de mirar a la derecha pasa a mirar abajo
        self.assertPunto(aplicar(rotacion(90), (1, 0)), (0, 1))

    def test_rotar_angulo_negativo(self):
        self.assertPunto(aplicar(rotacion(-90), (1, 0)), (0, -1))

    def test_traslacion(self):
        self.assertPunto(aplicar(traslacion(5, -3), (2, 4)), (7, 1))

    def test_composicion_traslacion_rotacion(self):
        # Primero rota (1, 0) a (0, 1) y después lo traslada
        matriz = traslacion(10, 20) @ rotacion(90)
        self.assertPunto(aplicar(matriz, (1, 0)), (10, 21))

    def test_el_orden_importa(self):
        # Primero traslada (1, 0) a (11, 20) y después lo rota
        matriz = rotacion(90) @ traslacion(10, 20)
        self.assertPunto(aplicar(matriz, (1, 0)), (-20, 11))


if __name__ == "__main__":
    unittest.main()
