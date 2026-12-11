import unittest

from game import config, level
from game.police import Policia
import math

from game.player import Jugador
from game.shooting import disparo, rayo_desde_camara
from render.camera import posicion_tercera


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

    def test_origen_y_personalizado(self):
        p = policia_en(8.0, 24.0)
        # Desde 1.9 m con pitch 0 el rayo pasa a la altura de la cabeza
        self.assertEqual(disparo(4.0, 24.0, 0.0, 0.0, [p], y=1.9), (p, True))
        # Desde 2.5 m pasa por encima del policía
        self.assertEqual(disparo(4.0, 24.0, 0.0, 0.0, [p], y=2.5), (None, False))


class TestMiraTerceraPersona(unittest.TestCase):
    def comprobar(self, jugador, apuntando, distancia):
        """Pone un policía en el centro de la mira y dispara desde rayo_desde_camara."""
        ojo, objetivo = posicion_tercera(jugador, apuntando)
        v = [objetivo[i] - ojo[i] for i in range(3)]
        largo = math.sqrt(sum(c * c for c in v))
        # Punto de la recta de la mira a `distancia` metros de la cámara
        punto = [ojo[i] + v[i] / largo * distancia for i in range(3)]
        p = policia_en(punto[0], punto[2])
        x, y, z = rayo_desde_camara(jugador, apuntando)
        self.assertEqual(disparo(x, z, jugador.yaw, jugador.pitch, [p], y=y)[0], p)

    def test_mira_y_rayo_coinciden(self):
        x, z = level.centro(7, 10)
        for yaw, pitch in ((0.0, 0.0), (180.0, 5.0), (150.0, -3.0)):
            j = Jugador(x, z, yaw)
            j.pitch = pitch
            for apuntando in (False, True):
                self.comprobar(j, apuntando, 7.0)

    def test_origen_junto_al_ladron(self):
        j = Jugador(4.0, 24.0, 0.0)
        x, y, z = rayo_desde_camara(j, False)
        self.assertAlmostEqual(y, config.ALTURA_PIVOTE)
        self.assertLessEqual(math.hypot(x - j.x, z - j.z), config.LADO_APUNTANDO + 1e-9)


if __name__ == "__main__":
    unittest.main()
