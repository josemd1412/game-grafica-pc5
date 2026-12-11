import unittest

from game import config, level
from game.police import Policia, crear_policias

CERO = lambda: 0.0
# Fila 8 del mapa (z = 17) es un pasillo libre
Z = 17.0


def policia():
    p = Policia([(6.0, Z), (20.0, Z)])   # mira hacia +x
    return p


class TestPolicia(unittest.TestCase):
    def test_inicio(self):
        p = policia()
        self.assertEqual((p.x, p.z, p.yaw), (6.0, Z, 0.0))
        self.assertTrue(p.vivo)
        self.assertEqual(p.vida, config.VIDA_POLICIA)

    def test_ve_de_frente(self):
        self.assertTrue(policia().ve(10.0, Z))

    def test_no_ve_a_la_espalda(self):
        self.assertFalse(policia().ve(2.0, Z))

    def test_no_ve_lejos(self):
        self.assertFalse(policia().ve(6.0 + config.VISION_DISTANCIA + 1, Z))

    def test_pared_bloquea_vision(self):
        # Fila 4 (z=9): pared en la columna 4 (x de 8 a 10)
        p = Policia([(6.0, 9.0), (7.0, 9.0)])
        self.assertFalse(p.ve(12.0, 9.0))

    def test_dispara_solo_tras_reaccion(self):
        p = policia()
        self.assertFalse(p.actualizar(0.5, 10.0, Z, CERO))
        self.assertTrue(p.alerta)
        self.assertTrue(p.actualizar(0.5, 10.0, Z, CERO))
        self.assertGreater(p.destello, 0)

    def test_cadencia_y_fallo(self):
        p = policia()
        self.assertTrue(p.actualizar(1.0, 10.0, Z, CERO))
        self.assertFalse(p.actualizar(0.5, 10.0, Z, CERO))      # aún en espera
        self.assertFalse(p.actualizar(1.0, 10.0, Z, lambda: 0.99))  # dispara pero falla
        self.assertGreater(p.destello, 0)

    def test_se_detiene_y_mira(self):
        p = policia()
        p.actualizar(0.5, 10.0, 19.0, CERO)
        self.assertEqual((p.x, p.z), (6.0, Z))
        self.assertGreater(p.yaw, 0)

    def test_pared_impide_disparar(self):
        p = Policia([(6.0, 9.0), (7.0, 9.0)])
        self.assertFalse(p.actualizar(5.0, 12.0, 9.0, CERO))
        self.assertFalse(p.alerta)

    def test_cabeza_mata(self):
        p = policia()
        p.recibir(True)
        self.assertFalse(p.vivo)

    def test_cuerpo_necesita_dos(self):
        p = policia()
        p.recibir(False)
        self.assertTrue(p.vivo)
        p.recibir(False)
        self.assertFalse(p.vivo)

    def test_muerto_no_ve_ni_dispara(self):
        p = policia()
        p.recibir(True)
        self.assertFalse(p.ve(10.0, Z))
        self.assertFalse(p.actualizar(5.0, 10.0, Z, CERO))
        self.assertEqual(p.tiempo_caido, 5.0)
        p.recibir(False)
        self.assertEqual(p.vida, 0)

    def test_herido_se_gira_y_queda_alertado(self):
        p = policia()
        p.recibir(False)
        # Jugador a la espalda: antes no lo veía, tras el disparo se gira
        self.assertFalse(p.ve(2.0, Z))
        p.actualizar(0.1, 2.0, Z, CERO)
        self.assertTrue(p.alerta)
        self.assertAlmostEqual(abs(p.yaw), 180.0)

    def test_patrulla_recorre_ruta(self):
        p = policia()
        p.actualizar(1.0, 100.0, 100.0, CERO)
        self.assertAlmostEqual(p.x, 6.0 + config.VELOCIDAD_POLICIA)
        # Tiempo suficiente para llegar al final y volver
        for _ in range(400):
            p.actualizar(0.1, 100.0, 100.0, CERO)
        self.assertTrue(6.0 <= p.x <= 20.0)
        self.assertFalse(level.es_pared(p.x, p.z))

    def test_patrulla_da_la_vuelta(self):
        p = policia()
        for _ in range(200):
            p.actualizar(0.1, 100.0, 100.0, CERO)
            if p.x >= 19.99:
                break
        p.actualizar(0.1, 100.0, 100.0, CERO)
        self.assertLess(p.x, 20.0)               # ya viene de regreso
        self.assertAlmostEqual(p.yaw % 360, 180.0, delta=1)

    def test_crear_policias(self):
        self.assertEqual(len(crear_policias()), len(level.RUTAS))

    def test_justicia_al_empezar(self):
        # Nadie ve al jugador en los primeros 3 segundos
        policias = crear_policias()
        x, z = level.INICIO
        for _ in range(180):
            for p in policias:
                self.assertFalse(p.ve(x, z))
                p.actualizar(1 / 60, x, z, CERO)


if __name__ == "__main__":
    unittest.main()
