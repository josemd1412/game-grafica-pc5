"""Pruebas de las escenas y del bucle, sin abrir ventana (nada se dibuja)."""
import math
import unittest

import main
import scenes
from game import config, level, shooting

DT = 1 / 60


def paso(escena, *nombres, raton=(0, 0)):
    """Un paso de simulación con esas acciones."""
    return escena.actualizar(scenes.Acciones(nombres, raton), DT)


def nunca():
    """Azar que hace fallar siempre a los policías."""
    return 1.0


def siempre():
    """Azar que hace acertar siempre a los policías."""
    return 0.0


class TestJuego(unittest.TestCase):
    def test_ganar(self):
        juego = scenes.EscenaJuego(azar=nunca)
        # Junto al botín, E
        juego.jugador.x, juego.jugador.z = level.BOTIN[0], level.BOTIN[1] + 1.5
        self.assertIs(paso(juego, "tomar"), juego)
        self.assertTrue(juego.reglas.tiene_botin)
        self.assertIn("Alarma", juego.mensaje)
        # En la furgoneta: pasan al zoológico
        juego.jugador.x, juego.jugador.z = level.SALIDA
        self.assertIs(paso(juego), juego)
        self.assertEqual(level.ESCENARIO, "zoo")
        self.assertEqual(juego.policias, [])
        self.assertIsNotNone(juego.tigre)
        # El ladrón aparece en la entrada del zoológico, lejos del tigre
        self.assertEqual((juego.jugador.x, juego.jugador.z), level.INICIO)
        # En la salida del zoológico: ganan
        juego.jugador.x, juego.jugador.z = level.SALIDA
        self.assertIsInstance(paso(juego), scenes.EscenaZoo)

    def test_reiniciar_vuelve_al_banco(self):
        juego = scenes.EscenaJuego(azar=nunca)
        juego.reglas.tomar_botin()
        juego.jugador.x, juego.jugador.z = level.SALIDA
        paso(juego)
        self.assertEqual(level.ESCENARIO, "zoo")
        scenes.EscenaJuego(azar=nunca)
        self.assertEqual(level.ESCENARIO, "banco")

    def test_salida_sin_botin_no_gana(self):
        juego = scenes.EscenaJuego(azar=nunca)
        juego.jugador.x, juego.jugador.z = level.SALIDA
        self.assertIs(paso(juego), juego)

    def test_e_lejos_del_botin_no_hace_nada(self):
        juego = scenes.EscenaJuego(azar=nunca)
        paso(juego, "tomar")
        self.assertFalse(juego.reglas.tiene_botin)

    def test_perder_por_disparos(self):
        juego = scenes.EscenaJuego(azar=siempre)
        policia = juego.policias[0]
        escena = juego
        nombres_vistos = set()
        for _ in range(60 * 60):
            # Siempre 3 m delante del policía, donde la ve
            rad = math.radians(policia.yaw)
            juego.jugador.x = policia.x + 3 * math.cos(rad)
            juego.jugador.z = policia.z + 3 * math.sin(rad)
            escena = paso(juego)
            if escena is not juego:
                break
            if juego.mensaje.startswith("Cayó"):
                nombres_vistos.add(juego.mensaje)
        self.assertIsInstance(escena, scenes.EscenaDerrota)
        self.assertEqual(escena.motivo, "Cayeron los tres ladrones")
        self.assertIn("Cayó Jason. Ahora juega Lucia", nombres_vistos)

    def test_reaparece_en_el_inicio_con_invulnerabilidad(self):
        juego = scenes.EscenaJuego(azar=nunca)
        juego.jugador.x, juego.jugador.z = level.SALIDA
        juego.reglas.vida = 1
        juego._recibir_disparo()
        self.assertEqual(juego.reglas.ladron, 1)
        self.assertEqual((juego.jugador.x, juego.jugador.z), level.INICIO)
        self.assertEqual(juego.jugador.yaw, level.YAW_INICIO)
        self.assertGreater(juego.invulnerable, 0)
        # Mientras es invulnerable, un acierto no le quita vida
        juego.azar = siempre
        vida = juego.reglas.vida
        policia = juego.policias[0]
        policia.tiempo_viendo = 5.0
        policia.x, policia.z = juego.jugador.x, juego.jugador.z - 3
        policia.yaw = 90
        paso(juego)
        self.assertEqual(juego.reglas.vida, vida)

    def test_perder_por_tiempo(self):
        juego = scenes.EscenaJuego(azar=nunca)
        juego.reglas.tiempo = DT / 2
        escena = paso(juego)
        self.assertIsInstance(escena, scenes.EscenaDerrota)
        self.assertEqual(escena.motivo, "Se acabó el tiempo")

    def test_r_dos_veces_reinicia(self):
        juego = scenes.EscenaJuego(azar=nunca)
        juego.reglas.disparar()
        self.assertIs(paso(juego, "reiniciar"), juego)   # la primera solo avisa
        nuevo = paso(juego, "reiniciar")
        self.assertIsInstance(nuevo, scenes.EscenaJuego)
        self.assertIsNot(nuevo, juego)
        self.assertEqual(nuevo.reglas.balas, config.BALAS_POR_LADRON)

    def test_r_en_pantallas_finales_reinicia(self):
        for final in (scenes.EscenaZoo(), scenes.EscenaDerrota("x")):
            # Las primeras 2 s se ignora R, para no saltarse el final sin verlo
            self.assertIs(paso(final, "reiniciar"), final)
            final.t = 3
            self.assertIs(paso(final), final)
            self.assertIsInstance(paso(final, "reiniciar"), scenes.EscenaJuego)

    def test_esc_en_partida_pide_confirmar(self):
        juego = scenes.EscenaJuego(azar=nunca)
        self.assertFalse(juego.quiere_salir())
        self.assertIn("Esc", juego.mensaje)
        self.assertTrue(juego.quiere_salir())

    def test_salida_sin_diamante_avisa(self):
        juego = scenes.EscenaJuego(azar=nunca)
        juego.policias = []
        juego.jugador.x, juego.jugador.z = level.SALIDA
        paso(juego)
        self.assertEqual(juego.reglas.estado, "jugando")
        self.assertIn("diamante", juego.mensaje)

    def test_cuatro_disparos_gastan_tres_balas(self):
        juego = scenes.EscenaJuego(azar=nunca)
        juego.jugador.yaw = 90          # hacia la pared de la entrada: no le da a nadie
        for _ in range(4):
            paso(juego, "disparar")
        self.assertEqual(juego.reglas.balas, 0)
        self.assertIn("Sin balas", juego.mensaje)

    def test_tiro_en_la_cabeza(self):
        juego = scenes.EscenaJuego(azar=nunca)
        policia = juego.policias[0]
        juego.jugador.x, juego.jugador.z = policia.x - 4, policia.z
        juego.jugador.yaw = 0
        # En tercera persona el disparo sale del hombro derecho: con yaw 0 la derecha es +z,
        # así que corremos al jugador para que el hombro quede alineado con el policía
        x, y, z = shooting.rayo_desde_camara(juego.jugador, True)
        juego.jugador.z -= z - policia.z
        x, y, z = shooting.rayo_desde_camara(juego.jugador, True)
        # Ángulo para que el rayo llegue a 1.9 m de alto (la cabeza)
        juego.jugador.pitch = math.degrees(math.atan2(1.9 - y, policia.x - x))
        paso(juego, "disparar")
        self.assertFalse(policia.vivo)
        self.assertEqual(juego.mensaje, "¡En la cabeza!")

    def test_flechas_giran_y_mouse_mira(self):
        juego = scenes.EscenaJuego(azar=nunca)
        yaw = juego.jugador.yaw
        paso(juego, "girar_derecha")
        self.assertGreater(juego.jugador.yaw, yaw)
        yaw = juego.jugador.yaw
        paso(juego, raton=(10, 0))
        self.assertAlmostEqual(juego.jugador.yaw, yaw + 10 * config.SENSIBILIDAD_RATON)

    def test_menus(self):
        titulo = scenes.EscenaTitulo()
        self.assertIs(paso(titulo), titulo)
        instrucciones = paso(titulo, "confirmar")
        self.assertIsInstance(instrucciones, scenes.EscenaInstrucciones)
        self.assertIsInstance(paso(instrucciones, "confirmar"), scenes.EscenaJuego)


class EscenaQueAnota:
    """Escena falsa que guarda las acciones que recibe en cada paso."""

    def __init__(self):
        self.recibidas = []

    def actualizar(self, acciones, dt):
        self.recibidas.append((set(acciones.nombres), acciones.raton))
        return self


class TestBucle(unittest.TestCase):
    def test_sin_pasos_la_pulsacion_espera(self):
        escena = EscenaQueAnota()
        pulsadas = {"disparar"}
        _, raton, sobra = main.simular(escena, set(), pulsadas, (5, 0), main.PASO / 2)
        self.assertEqual(escena.recibidas, [])
        self.assertEqual(pulsadas, {"disparar"})     # se guarda para el siguiente fotograma
        self.assertEqual(raton, (5, 0))
        self.assertAlmostEqual(sobra, main.PASO / 2)

    def test_varios_pasos_la_pulsacion_va_una_vez(self):
        escena = EscenaQueAnota()
        pulsadas = {"disparar"}
        main.simular(escena, {"adelante"}, pulsadas, (5, 0), main.PASO * 3.5)
        self.assertEqual(len(escena.recibidas), 3)
        self.assertEqual(escena.recibidas[0], ({"adelante", "disparar"}, (5, 0)))
        self.assertEqual(escena.recibidas[1], ({"adelante"}, (0, 0)))
        self.assertEqual(escena.recibidas[2], ({"adelante"}, (0, 0)))
        self.assertEqual(pulsadas, set())


if __name__ == "__main__":
    unittest.main()
