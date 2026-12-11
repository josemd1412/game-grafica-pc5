import unittest

from game import config, level
from game.police import Policia
from game.shooting import disparo


def policia_en(x, z):
    p = Policia([(x, z), (x + 1, z)])
    return p


class TestDisparo(unittest.TestCase):
    def test_cuerpo(self):
        p = policia_en(8.0, 24.0)
        # Desde los ojos (1.6 m) con pitch 0 se da en el cuerpo
        self.assertEqual(disparo(4.0, 24.0, 0.0, 0.0, [p]), (p, False))

    def test_cabeza(self):
        p = policia_en(8.0, 24.0)
        # A 4 m, pitch de 1.5 grados sube ~0.1 m... usamos 3 grados: ~0.2 m
        self.assertEqual(disparo(4.0, 24.0, 0.0, 3.0, [p]), (p, True))

    def test_pared_bloquea(self):
        # Fila 8 (z=17): hay una pared '#' en la columna 3-4 de la fila 6-7, no en 8.
        # Usamos la fila 4 (z=9): pared en columnas 4 y 10.
        p = policia_en(16.0, 9.0)
        self.assertEqual(disparo(7.0, 9.0, 0.0, 0.0, [p]), (None, False))

    def test_muerto_no_recibe(self):
        p = policia_en(8.0, 24.0)
        p.recibir(True)
        self.assertEqual(disparo(4.0, 24.0, 0.0, 0.0, [p]), (None, False))

    def test_no_modifica(self):
        p = policia_en(8.0, 24.0)
        disparo(4.0, 24.0, 0.0, 0.0, [p])
        self.assertEqual(p.vida, config.VIDA_POLICIA)

    def test_techo_y_suelo(self):
        p = policia_en(8.0, 24.0)
        self.assertEqual(disparo(4.0, 24.0, 0.0, 60.0, [p]), (None, False))
        self.assertEqual(disparo(4.0, 24.0, 0.0, -60.0, [p]), (None, False))

    def test_primero_alcanzado(self):
        cerca, lejos = policia_en(8.0, 24.0), policia_en(12.0, 24.0)
        self.assertEqual(disparo(4.0, 24.0, 0.0, 0.0, [lejos, cerca])[0], cerca)

    def test_fuera_de_punteria(self):
        p = policia_en(8.0, 24.0)
        self.assertEqual(disparo(4.0, 24.0, 90.0, 0.0, [p]), (None, False))


if __name__ == "__main__":
    unittest.main()
