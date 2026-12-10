"""Pruebas de las reglas (los casos del plan de pruebas)."""
import unittest

from game import config
from game.rules import Reglas

FUENTES = [ladron["fuente"] for ladron in config.LADRONES]
NOMBRES = [ladron["nombre"] for ladron in config.LADRONES]


def mentir_tres_veces(reglas):
    """Cuenta la misma versión desde las tres fuentes."""
    for fuente in FUENTES:
        reglas.mentir(fuente, "moto")


class TestReglas(unittest.TestCase):

    def setUp(self):
        self.reglas = Reglas()

    def test_tres_fuentes_misma_version(self):
        mentir_tres_veces(self.reglas)
        self.assertEqual(self.reglas.creencia, 3)
        self.assertEqual(self.reglas.sospecha, 0)

    def test_fuente_repetida(self):
        self.reglas.mentir("telefono", "moto")
        self.reglas.mentir("telefono", "moto")
        self.assertEqual(self.reglas.creencia, 1)
        self.assertEqual(self.reglas.sospecha, config.CASTIGO_REPETIR)

    def test_version_distinta(self):
        self.reglas.mentir("telefono", "moto")
        mensaje = self.reglas.mentir("vehiculo", "lancha")
        self.assertEqual(self.reglas.creencia, 1)
        self.assertEqual(self.reglas.sospecha, config.CASTIGO_CONTRADECIR)
        self.assertEqual(self.reglas.version, "moto")
        self.assertNotIn("vehiculo", self.reglas.fuentes_usadas)
        # El mensaje no le recuerda al jugador la versión correcta
        self.assertNotIn("moto", mensaje.lower())

    def test_visto_cuatro_segundos(self):
        for _ in range(4):
            self.reglas.actualizar(1.0, True)
        self.assertEqual(self.reglas.sospecha, config.SOSPECHA_MAXIMA)
        self.assertEqual(self.reglas.estado, "perdido")
        self.assertNotEqual(self.reglas.motivo, "")

    def test_se_acaba_el_tiempo(self):
        self.reglas.actualizar(config.TIEMPO_PARTIDA, False)
        self.assertEqual(self.reglas.tiempo, 0)
        self.assertEqual(self.reglas.estado, "perdido")
        self.assertNotEqual(self.reglas.motivo, "")

    def test_escapar_sin_creencia_no_cuenta(self):
        self.reglas.mentir("telefono", "moto")
        for nombre in NOMBRES:
            self.reglas.escapar(nombre)
        self.assertEqual(self.reglas.a_salvo, set())
        self.assertEqual(self.reglas.estado, "jugando")

    def test_los_tres_escapan_y_ganan(self):
        mentir_tres_veces(self.reglas)
        for nombre in NOMBRES:
            self.assertEqual(self.reglas.estado, "jugando")
            self.reglas.escapar(nombre)
        self.assertEqual(self.reglas.estado, "ganado")
        self.assertEqual(self.reglas.motivo, "")

    def test_partida_terminada_no_cambia(self):
        self.reglas.actualizar(config.TIEMPO_PARTIDA, False)
        antes = {clave: str(valor) for clave, valor in vars(self.reglas).items()}

        mentir_tres_veces(self.reglas)
        self.reglas.actualizar(10.0, True)
        for nombre in NOMBRES:
            self.reglas.escapar(nombre)

        despues = {clave: str(valor) for clave, valor in vars(self.reglas).items()}
        self.assertEqual(despues, antes)

    # Detalles extra de las reglas

    def test_castigo_al_mentir_tambien_hace_perder(self):
        self.reglas.mentir("telefono", "moto")
        while self.reglas.estado == "jugando":
            self.reglas.mentir("telefono", "moto")
        self.assertEqual(self.reglas.sospecha, config.SOSPECHA_MAXIMA)
        self.assertEqual(self.reglas.estado, "perdido")
        self.assertNotEqual(self.reglas.motivo, "")

    def test_sospecha_no_baja_de_cero(self):
        self.reglas.actualizar(5.0, False)
        self.assertEqual(self.reglas.sospecha, 0)


if __name__ == "__main__":
    unittest.main()
