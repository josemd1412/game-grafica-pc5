import math
import unittest

from game import config, level
from game.shooting import disparo
from game.tiger import Tigre

DT = 1 / 60


def simular(tigre, segundos, x, z):
    """Avanza al tigre; devuelve cuántos zarpazos alcanzaron al jugador quieto en (x, z)."""
    golpes = 0
    for _ in range(int(segundos / DT)):
        if tigre.actualizar(DT, x, z, azar=lambda: 0.5):
            golpes += 1
    return golpes


class TestTigre(unittest.TestCase):
    def setUp(self):
        level.cambiar("zoo")

    def tearDown(self):
        level.cambiar("banco")

    def test_persigue_y_se_acerca(self):
        t = Tigre(*level.centro(7, 10))
        jx, jz = level.centro(7, 16)
        antes = math.hypot(jx - t.x, jz - t.z)
        simular(t, 1.0, jx, jz)
        self.assertEqual(t.estado, "perseguir")
        self.assertLess(math.hypot(jx - t.x, jz - t.z), antes - 2.0)
        self.assertGreater(t.yaw, 45)      # camina hacia +z

    def test_rodea_pared(self):
        # Tigre dentro de su jaula (abierta por abajo) y jugador al otro lado del muro
        t = Tigre(*level.centro(7, 8))
        jx, jz = level.centro(5, 8)
        self.assertFalse(level.hay_linea_de_vista((t.x, t.z), (jx, jz)))
        t.recibir(False)                    # enfurecido: persigue sin verlo
        self.assertGreater(simular(t, 6.0, jx, jz), 0)
        self.assertLessEqual(math.hypot(jx - t.x, jz - t.z), config.TIGRE_ALCANCE)
        self.assertFalse(level.choca(t.x, t.z, 0.5))

    def test_zarpazo_solo_en_alcance(self):
        x, z = level.centro(7, 16)
        t = Tigre(x, z)
        # Lejos: el primer paso no golpea
        self.assertFalse(t.actualizar(DT, x + 6.0, z))
        cerca = Tigre(x, z)
        self.assertTrue(cerca.actualizar(DT, x + 1.0, z))
        self.assertEqual(cerca.estado, "atacar")
        self.assertGreater(cerca.zarpazo, 0)

    def test_cadencia(self):
        x, z = level.centro(7, 16)
        t = Tigre(x, z)
        golpes = simular(t, 3.0, x + 1.0, z)
        esperado = 1 + int(3.0 / config.TIGRE_SEGUNDOS_ENTRE_ZARPAZOS)
        self.assertIn(golpes, (esperado - 1, esperado))

    def test_muerto_no_ataca(self):
        x, z = level.centro(7, 16)
        t = Tigre(x, z)
        for _ in range(config.TIGRE_VIDA):
            t.recibir(False)
        self.assertFalse(t.vivo)
        self.assertEqual(simular(t, 2.0, x + 1.0, z), 0)
        self.assertEqual((t.x, t.z), (x, z))
        self.assertAlmostEqual(t.tiempo_caido, 2.0, delta=0.05)

    def test_recibir_resta_vida(self):
        t = Tigre(*level.centro(7, 16))
        t.recibir(False)
        self.assertEqual(t.vida, config.TIGRE_VIDA - 1)
        t.recibir(True)
        self.assertEqual(t.vida, config.TIGRE_VIDA - 3)
        self.assertTrue(t.vivo)
        t.recibir(True)
        self.assertFalse(t.vivo)
        self.assertEqual(t.vida, 0)

    def test_disparo_alcanza_al_tigre(self):
        t = Tigre(*level.centro(9, 16))
        x, z = level.centro(5, 16)
        # Recto desde el hombro (1.55 m) le da: el blanco del tigre es generoso (1.65 m)
        self.assertIs(disparo(x, z, 0.0, 0.0, [t], y=config.ALTURA_PIVOTE)[0], t)
        # Muy por encima, falla
        self.assertEqual(disparo(x, z, 0.0, 20.0, [t]), (None, False))
        # Apuntando hacia abajo, al cuerpo
        blanco, en_cabeza = disparo(x, z, 0.0, -7.0, [t])
        self.assertIs(blanco, t)
        self.assertFalse(en_cabeza)

    def test_disparo_no_atraviesa_pared(self):
        # Jaula del tigre: muro en la columna 6, filas 7 a 9
        t = Tigre(*level.centro(7, 8))
        x, z = level.centro(4, 8)
        self.assertEqual(disparo(x, z, 0.0, -5.0, [t]), (None, False))

    def test_no_alcanza_al_empezar(self):
        t = Tigre(*level.TIGRE)
        jx, jz = level.INICIO
        for _ in range(int(3.0 / DT)):
            self.assertFalse(t.actualizar(DT, jx, jz))
        self.assertGreater(math.hypot(jx - t.x, jz - t.z), config.TIGRE_ALCANCE)

    def test_herido_se_activa_y_cuenta(self):
        t = Tigre(*level.centro(7, 16))
        self.assertGreater(t.herido, 1.0)          # nunca recibió: grande
        t.recibir(False)
        self.assertEqual(t.herido, 0.0)
        simular(t, 0.5, *level.INICIO)
        self.assertAlmostEqual(t.herido, 0.5, delta=0.05)

    def test_t_estado_se_reinicia_al_cambiar(self):
        x, z = level.centro(7, 16)
        t = Tigre(x, z)
        simular(t, 1.0, *level.INICIO)             # lejos: ronda
        self.assertEqual(t.estado, "rondar")
        self.assertAlmostEqual(t.t_estado, 1.0, delta=0.05)
        simular(t, 0.1, x + 1.0, z)                # al alcance: ataca
        self.assertEqual(t.estado, "atacar")
        self.assertLess(t.t_estado, 0.1)


if __name__ == "__main__":
    unittest.main()
