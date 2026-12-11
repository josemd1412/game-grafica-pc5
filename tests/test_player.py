"""Pruebas del jugador (sin pygame ni OpenGL)."""
import unittest

from game import config, level
from game.player import Jugador


class TestJugador(unittest.TestCase):
    def test_inicio(self):
        j = Jugador()
        self.assertEqual((j.x, j.z, j.yaw, j.pitch),
                         (level.INICIO[0], level.INICIO[1], level.YAW_INICIO, 0.0))

    def test_avanza_segun_yaw(self):
        j = Jugador(x=14.0, z=24.0, yaw=0.0)  # yaw 0 = hacia +x
        j.mover(1, 0, 0.1)
        self.assertAlmostEqual(j.x, 14.0 + config.VELOCIDAD_JUGADOR * 0.1)
        self.assertAlmostEqual(j.z, 24.0)

    def test_avanza_hacia_menos_z_con_yaw_inicial(self):
        j = Jugador()
        z0 = j.z
        j.mover(1, 0, 0.1)
        self.assertLess(j.z, z0)

    def test_derecha_con_yaw_menos_90_es_mas_x(self):
        j = Jugador(x=14.0, z=24.0, yaw=-90.0)
        j.mover(0, 1, 0.1)
        self.assertGreater(j.x, 14.0)
        self.assertAlmostEqual(j.z, 24.0)

    def test_diagonal_normalizada(self):
        j = Jugador(x=14.0, z=24.0, yaw=0.0)
        j.mover(1, 1, 0.1)
        dist = ((j.x - 14.0) ** 2 + (j.z - 24.0) ** 2) ** 0.5
        self.assertAlmostEqual(dist, config.VELOCIDAD_JUGADOR * 0.1)

    def test_no_atraviesa_paredes(self):
        j = Jugador(x=3.0, z=24.0, yaw=180.0)  # mirando a -x, pared en x < 2
        for _ in range(100):
            j.mover(1, 0, 0.1)
        self.assertFalse(level.choca(j.x, j.z, config.RADIO_JUGADOR))
        self.assertGreater(j.x, 2.0)

    def test_resbala_por_la_pared(self):
        j = Jugador(x=3.0, z=24.0, yaw=135.0)  # diagonal hacia -x y +z
        z0 = j.z
        for _ in range(5):
            j.mover(1, 0, 0.1)
        self.assertGreater(j.z, z0)  # sigue avanzando en z aunque x está bloqueada
        self.assertFalse(level.choca(j.x, j.z, config.RADIO_JUGADOR))

    def test_pitch_limitado(self):
        j = Jugador()
        j.mirar(0, -100000)
        self.assertEqual(j.pitch, 80.0)
        j.mirar(0, 100000)
        self.assertEqual(j.pitch, -80.0)

    def test_mirar_derecha_aumenta_yaw(self):
        j = Jugador(yaw=0.0)
        j.mirar(10, 0)
        self.assertAlmostEqual(j.yaw, 10 * config.SENSIBILIDAD_RATON)

    def test_mirar_abajo_baja_pitch(self):
        j = Jugador()
        j.mirar(0, 10)
        self.assertLess(j.pitch, 0)


    def test_salto_sube_y_aterriza(self):
        j = Jugador(*level.INICIO)
        j.saltar()
        alturas = []
        for _ in range(120):
            j.actualizar_salto(1 / 60)
            alturas.append(j.y)
        self.assertGreater(max(alturas), 0.7)
        self.assertEqual(j.y, 0.0)
        self.assertTrue(j.en_el_suelo())

    def test_no_hay_doble_salto(self):
        j = Jugador(*level.INICIO)
        j.saltar()
        j.actualizar_salto(0.1)
        vy = j.vy
        j.saltar()
        self.assertEqual(j.vy, vy)


    def test_cuerpo_gira_hacia_donde_camina(self):
        j = Jugador(*level.INICIO, yaw=0.0)
        # S: se da la vuelta y camina hacia la cámara (180 grados)
        for _ in range(60):
            j.girar_cuerpo(-1, 0, False, 1 / 60)
        self.assertAlmostEqual(abs(j.cuerpo % 360), 180.0)
        # D: hacia la derecha de la cámara (90 grados)
        for _ in range(60):
            j.girar_cuerpo(0, 1, False, 1 / 60)
        self.assertAlmostEqual(j.cuerpo % 360, 90.0)

    def test_al_apuntar_mira_con_la_camara(self):
        j = Jugador(*level.INICIO, yaw=30.0)
        j.cuerpo = 200.0
        for _ in range(60):
            j.girar_cuerpo(0, 0, True, 1 / 60)
        self.assertAlmostEqual(j.cuerpo % 360, 30.0)

    def test_el_giro_es_gradual(self):
        j = Jugador(*level.INICIO, yaw=0.0)
        j.girar_cuerpo(-1, 0, False, 1 / 60)
        self.assertLess(abs(j.cuerpo), 180.0)


if __name__ == "__main__":
    unittest.main()
