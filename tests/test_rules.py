"""Pruebas de las reglas del juego."""
import unittest

from game import config
from game.rules import Reglas


def hacer_caer(r):
    """Dispara al ladrón actual hasta que caiga."""
    for _ in range(config.VIDA_LADRON):
        r.recibir_disparo()


class TestReglas(unittest.TestCase):
    def test_estado_inicial(self):
        r = Reglas()
        self.assertEqual(r.estado, "jugando")
        self.assertEqual(r.motivo, "")
        self.assertEqual(r.balas, 3)
        self.assertEqual(r.vida, 3)
        self.assertEqual(r.ladrones_restantes, 3)
        self.assertFalse(r.tiene_botin)

    def test_disparar_tres_veces(self):
        r = Reglas()
        for _ in range(3):
            self.assertTrue(r.disparar())
        self.assertEqual(r.balas, 0)
        self.assertFalse(r.disparar())
        self.assertEqual(r.balas, 0)

    def test_tres_disparos_hacen_caer_al_ladron(self):
        r = Reglas()
        r.disparar()
        self.assertFalse(r.recibir_disparo())
        self.assertFalse(r.recibir_disparo())
        self.assertEqual(r.vida, 1)
        self.assertTrue(r.recibir_disparo())
        self.assertEqual(r.ladron, 1)
        self.assertEqual(r.balas, 3)
        self.assertEqual(r.vida, 3)
        self.assertEqual(r.ladrones_restantes, 2)
        self.assertEqual(r.estado, "jugando")

    def test_botin_se_conserva_al_caer(self):
        r = Reglas()
        r.tomar_botin()
        hacer_caer(r)
        self.assertTrue(r.tiene_botin)

    def test_caen_los_tres(self):
        r = Reglas()
        for _ in range(3):
            hacer_caer(r)
        self.assertEqual(r.estado, "perdido")
        self.assertNotEqual(r.motivo, "")
        self.assertEqual(r.ladrones_restantes, 0)

    def test_pasan_180_segundos(self):
        r = Reglas()
        r.actualizar(179.0)
        self.assertEqual(r.estado, "jugando")
        r.actualizar(1.0)
        self.assertEqual(r.estado, "perdido")
        self.assertEqual(r.tiempo, 0.0)
        self.assertNotEqual(r.motivo, "")

    def test_salida_sin_botin_no_gana(self):
        r = Reglas()
        r.llegar_salida()
        self.assertEqual(r.estado, "jugando")

    def test_salida_del_banco_lleva_al_zoo(self):
        r = Reglas()
        r.tomar_botin()
        self.assertTrue(r.llegar_salida())
        self.assertEqual(r.escenario, "zoo")
        self.assertEqual(r.estado, "jugando")

    def test_salida_del_zoo_gana(self):
        r = Reglas()
        r.tomar_botin()
        r.llegar_salida()
        self.assertFalse(r.llegar_salida())
        self.assertEqual(r.estado, "ganado")

    def test_partida_terminada_nada_cambia(self):
        r = Reglas()
        r.tomar_botin()
        r.llegar_salida()
        r.llegar_salida()
        tiempo = r.tiempo
        self.assertFalse(r.disparar())
        self.assertFalse(r.recibir_disparo())
        r.actualizar(500.0)
        self.assertEqual(r.estado, "ganado")
        self.assertEqual(r.balas, 3)
        self.assertEqual(r.vida, 3)
        self.assertEqual(r.tiempo, tiempo)

    def test_perdida_no_se_revierte(self):
        r = Reglas()
        r.actualizar(500.0)
        motivo = r.motivo
        r.tomar_botin()
        r.llegar_salida()
        self.assertEqual(r.estado, "perdido")
        self.assertEqual(r.motivo, motivo)
        self.assertFalse(r.tiene_botin)


if __name__ == "__main__":
    unittest.main()
