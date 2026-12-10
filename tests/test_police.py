"""Pruebas de game/police.py."""
import math
import unittest
from unittest import mock

from game import config, level, police


def centro(columna, fila):
    """Centro en píxeles de una casilla."""
    mitad = config.CASILLA / 2
    return (columna * config.CASILLA + mitad, fila * config.CASILLA + mitad)


def policia_mirando_derecha(columna, fila):
    """Policía en esa casilla; su ruta va hacia la derecha, así que mira a 0 grados."""
    x, y = centro(columna, fila)
    return police.Policia([(x, y), (x + 100, y)])


class PruebasVista(unittest.TestCase):
    # La fila 12 del mapa es un pasillo sin paredes.

    def test_ve_de_frente_y_cerca(self):
        p = policia_mirando_derecha(10, 12)
        self.assertTrue(p.ve(p.x + 60, p.y))

    def test_no_ve_a_su_espalda(self):
        p = policia_mirando_derecha(10, 12)
        self.assertFalse(p.ve(p.x - 60, p.y))

    def test_no_ve_mas_alla_del_radio(self):
        p = policia_mirando_derecha(10, 12)
        self.assertFalse(p.ve(p.x + config.CONO_RADIO + 1, p.y))

    def test_limite_del_angulo(self):
        p = policia_mirando_derecha(10, 12)
        for grados, esperado in ((25, True), (-25, True), (35, False), (-35, False)):
            x = p.x + 40 * math.cos(math.radians(grados))
            y = p.y + 40 * math.sin(math.radians(grados))
            self.assertEqual(p.ve(x, y), esperado, grados)

    def test_no_ve_a_traves_de_una_pared(self):
        # La columna 8, fila 3, es la pared entre la bóveda y el salón
        p = policia_mirando_derecha(7, 3)
        x, y = centro(9, 3)
        self.assertTrue(level.es_pared(*centro(8, 3)))
        self.assertFalse(level.es_pared(x, y))
        self.assertLess(x - p.x, config.CONO_RADIO)
        self.assertFalse(p.ve(x, y))


class PruebasCono(unittest.TestCase):
    def test_cantidad_de_vertices(self):
        p = policia_mirando_derecha(10, 12)
        cono = p.cono()
        self.assertEqual(len(cono), config.CONO_RAYOS + 1)
        self.assertEqual(cono[0], (p.x, p.y))

    def test_rayos_libres_llegan_al_radio_y_cubren_el_angulo(self):
        p = policia_mirando_derecha(12, 16)
        # Simulamos un mapa sin paredes: ningún rayo se debe cortar antes
        with mock.patch.object(level, "es_pared", return_value=False):
            puntas = p.cono()[1:]
        for x, y in puntas:
            self.assertAlmostEqual(math.hypot(x - p.x, y - p.y), config.CONO_RADIO)
        for (x, y), grados in ((puntas[0], -30), (puntas[-1], 30)):
            self.assertAlmostEqual(math.degrees(math.atan2(y - p.y, x - p.x)), grados)

    def test_rayos_se_detienen_en_la_pared(self):
        p = policia_mirando_derecha(7, 3)
        borde = 8 * config.CASILLA   # lado izquierdo de la pared
        for x, y in p.cono()[1:]:
            self.assertLess(x, borde)
            self.assertFalse(level.es_pared(x, y))


class PruebasPatrulla(unittest.TestCase):
    def test_avanza_a_su_velocidad(self):
        p = police.Policia([(100, 100), (200, 100)])
        p.actualizar(0.5)
        self.assertAlmostEqual(p.x, 100 + config.VELOCIDAD_POLICIA * 0.5)
        self.assertAlmostEqual(p.y, 100)

    def test_no_se_pasa_del_punto(self):
        p = police.Policia([(100, 100), (110, 100), (110, 200)])
        p.actualizar(1.0)
        self.assertEqual((p.x, p.y), (110, 100))

    def test_recorre_la_ruta_en_ciclo_mirando_hacia_donde_camina(self):
        ruta = [(100, 100), (160, 100), (160, 160), (100, 160)]
        p = police.Policia(ruta)
        # Cada lado mide 60 px; con VELOCIDAD_POLICIA = 60 se tarda 1 segundo
        segundos = 60 / config.VELOCIDAD_POLICIA
        esperado = [(ruta[1], 0), (ruta[2], 90), (ruta[3], 180), (ruta[0], -90),
                    (ruta[1], 0)]
        for punto, angulo in esperado:
            p.actualizar(segundos)
            self.assertAlmostEqual(p.x, punto[0])
            self.assertAlmostEqual(p.y, punto[1])
            self.assertAlmostEqual(p.angulo, angulo)

    def test_crear_policias(self):
        policias = police.crear_policias()
        self.assertEqual(len(policias), len(level.RUTAS))
        for p, ruta in zip(policias, level.RUTAS):
            self.assertEqual((p.x, p.y), ruta[0])


if __name__ == "__main__":
    unittest.main()
