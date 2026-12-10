"""Pruebas de las escenas, sin abrir ventana: solo se llama a actualizar()."""
import unittest

import pygame

import main
import scenes
from game import config, level, police
from render import hud

PASO = 1 / 60


def correr(escena, segundos, acciones=()):
    """Mantiene esas acciones durante un rato y devuelve la escena resultante."""
    for _ in range(round(segundos / PASO)):
        escena = escena.actualizar(set(acciones), PASO)
    return escena


def pulsar(escena, accion):
    """Un solo paso con esa acción."""
    return escena.actualizar({accion}, PASO)


def poner(escena, posicion):
    """Teletransporta al ladrón activo."""
    escena.ladron.x, escena.ladron.y = posicion


def mentir(escena, version="lancha"):
    """El ladrón activo va a su punto, elige versión y mantiene E."""
    fuente = escena.ladron.fuente
    poner(escena, level.PUNTOS[fuente])
    pulsar(escena, f"version_{version}")
    correr(escena, config.SEGUNDOS_PARA_MENTIR[fuente] + 0.1, {"usar"})
    correr(escena, PASO)     # suelta E


# Un policía quieto (su ruta es un solo punto) que mira a la derecha,
# y un lugar justo delante de él
PUESTO = (11 * 32 + 16, 12 * 32 + 16)
DELANTE = (PUESTO[0] + 60, PUESTO[1])


class PruebaPartida(unittest.TestCase):

    def setUp(self):
        self.escena = scenes.EscenaJuego()
        self.escena.policias = []

    def test_ganar_partida_completa(self):
        e = self.escena
        for i in range(3):
            pulsar(e, f"ladron_{i + 1}")
            mentir(e)
            self.assertEqual(e.reglas.creencia, i + 1)
        # Cada uno va a la salida; el juego pasa solo al siguiente
        for _ in range(3):
            self.assertFalse(e.ladron.a_salvo)
            poner(e, level.SALIDA)
            correr(e, PASO)
        self.assertEqual(e.reglas.estado, "ganado")

    def test_perder_por_ser_visto(self):
        e = self.escena
        e.policias = [police.Policia([PUESTO])]
        poner(e, DELANTE)
        correr(e, 4)
        self.assertEqual(e.reglas.estado, "perdido")
        self.assertEqual(e.reglas.sospecha, config.SOSPECHA_MAXIMA)

    def test_perder_por_tiempo(self):
        e = self.escena
        correr(e, config.TIEMPO_PARTIDA + 1)
        self.assertEqual(e.reglas.estado, "perdido")
        self.assertIn("tiempo", e.reglas.motivo)

    def test_reiniciar_borra_todo(self):
        e = self.escena
        mentir(e)
        pulsar(e, "ladron_2")
        e.reglas.tiempo = PASO / 2
        correr(e, PASO)
        self.assertEqual(e.reglas.estado, "perdido")

        nueva = pulsar(e, "reiniciar")
        self.assertIsNot(nueva, e)
        self.assertEqual(nueva.reglas.estado, "jugando")
        self.assertEqual(nueva.reglas.creencia, 0)
        self.assertEqual(nueva.reglas.sospecha, 0)
        self.assertEqual(nueva.reglas.tiempo, config.TIEMPO_PARTIDA)
        self.assertIsNone(nueva.reglas.version)
        self.assertEqual(nueva.activo, 0)
        self.assertEqual(len(nueva.policias), 3)
        for ladron in nueva.ladrones:
            self.assertEqual((ladron.x, ladron.y), level.INICIOS[ladron.nombre])


class PruebaMentira(unittest.TestCase):

    def setUp(self):
        self.escena = scenes.EscenaJuego()
        self.escena.policias = []
        poner(self.escena, level.PUNTOS["telefono"])

    def test_sin_version_no_avanza(self):
        correr(self.escena, 2, {"usar"})
        self.assertEqual(self.escena.progreso, 0)
        self.assertEqual(self.escena.reglas.creencia, 0)
        self.assertIn("elige", self.escena.mensaje)

    def test_soltar_e_reinicia_el_progreso(self):
        pulsar(self.escena, "version_moto")
        correr(self.escena, 0.3, {"usar"})
        self.assertGreater(self.escena.progreso, 0)
        correr(self.escena, PASO)
        self.assertEqual(self.escena.progreso, 0)
        self.assertEqual(self.escena.seleccion, "moto")

    def test_alejarse_reinicia_el_intento(self):
        pulsar(self.escena, "version_moto")
        correr(self.escena, 0.3, {"usar"})
        poner(self.escena, level.INICIOS["jason"])
        correr(self.escena, PASO, {"usar"})
        self.assertEqual(self.escena.progreso, 0)
        self.assertIsNone(self.escena.seleccion)
        self.assertFalse(self.escena.en_punto)

    def test_tras_mentir_se_borra_la_seleccion_y_queda_el_mensaje(self):
        pulsar(self.escena, "version_moto")
        correr(self.escena, 1.5, {"usar"})     # sigue apretando E de más
        self.assertEqual(self.escena.reglas.creencia, 1)
        self.assertIsNone(self.escena.seleccion)
        self.assertEqual(self.escena.mensaje, "¡Se lo creyeron!")
        correr(self.escena, scenes.SEGUNDOS_MENSAJE)
        self.assertEqual(self.escena.mensaje, "")

    def test_repetir_en_un_punto_usado_no_castiga(self):
        mentir(self.escena)
        mentir(self.escena)
        self.assertEqual(self.escena.reglas.creencia, 1)
        self.assertEqual(self.escena.reglas.sospecha, 0)
        self.assertEqual(self.escena.progreso, 0)
        self.assertEqual(self.escena.mensaje, hud.MENSAJE_LISTO)
        # Al cambiar de ladrón el aviso desaparece
        pulsar(self.escena, "ladron_2")
        self.assertEqual(self.escena.mensaje, "")

    def test_con_creencia_3_no_se_miente_ni_hay_castigo(self):
        self.escena.reglas.creencia = 3
        self.escena.reglas.version = "lancha"
        mentir(self.escena, "moto")
        self.assertEqual(self.escena.reglas.creencia, 3)
        self.assertEqual(self.escena.reglas.sospecha, 0)
        self.assertEqual(self.escena.progreso, 0)

    def test_punto_de_otro(self):
        poner(self.escena, level.PUNTOS["computadora"])
        correr(self.escena, 4, {"usar"})
        self.assertEqual(self.escena.reglas.creencia, 0)
        self.assertIn("CJ", self.escena.mensaje)


class PruebaCambioYPolicias(unittest.TestCase):

    def test_no_se_elige_a_un_ladron_a_salvo(self):
        e = scenes.EscenaJuego()
        e.ladrones[1].a_salvo = True
        pulsar(e, "ladron_2")
        self.assertEqual(e.activo, 0)

    def test_gracia_al_cambiar(self):
        e = scenes.EscenaJuego()
        e.policias = [police.Policia([PUESTO])]
        e.ladrones[1].x, e.ladrones[1].y = DELANTE
        pulsar(e, "ladron_2")
        correr(e, 0.8)
        self.assertEqual(e.reglas.sospecha, 0)
        correr(e, 1)
        self.assertGreater(e.reglas.sospecha, 0)

    def test_cambiar_sin_parar_no_da_gracia_infinita(self):
        e = scenes.EscenaJuego()
        e.policias = [police.Policia([PUESTO])]
        for ladron in e.ladrones:
            ladron.x, ladron.y = DELANTE
        for i in range(8):
            pulsar(e, f"ladron_{i % 2 + 1}")
            correr(e, 0.5)
        self.assertGreater(e.reglas.sospecha, 50)

    def test_los_escondidos_no_son_vistos(self):
        e = scenes.EscenaJuego()
        e.policias = [police.Policia([PUESTO])]
        e.ladrones[1].x, e.ladrones[1].y = DELANTE
        correr(e, 3)
        self.assertEqual(e.reglas.sospecha, 0)

    def test_con_creencia_3_se_van_los_policias(self):
        e = scenes.EscenaJuego()
        e.reglas.creencia = 2
        e.reglas.version = "lancha"
        poner(e, level.PUNTOS["telefono"])
        pulsar(e, "version_lancha")
        # Sin policías cerca mientras miente
        e.policias = [police.Policia([PUESTO])]
        correr(e, 0.6, {"usar"})
        self.assertEqual(e.reglas.creencia, 3)
        self.assertEqual(e.policias, [])


class PruebaReiniciar(unittest.TestCase):

    def setUp(self):
        self.escena = scenes.EscenaJuego()
        self.escena.policias = []

    def test_una_sola_r_no_reinicia(self):
        self.assertIs(pulsar(self.escena, "reiniciar"), self.escena)
        self.assertEqual(self.escena.mensaje, "Pulsa R otra vez para reiniciar")

    def test_dos_r_seguidas_reinician(self):
        pulsar(self.escena, "reiniciar")
        correr(self.escena, 1.5)
        nueva = pulsar(self.escena, "reiniciar")
        self.assertIsNot(nueva, self.escena)
        self.assertIsInstance(nueva, scenes.EscenaJuego)

    def test_la_segunda_r_tarde_no_reinicia(self):
        pulsar(self.escena, "reiniciar")
        correr(self.escena, scenes.SEGUNDOS_CONFIRMAR_REINICIO + 0.1)
        self.assertEqual(self.escena.mensaje, "")
        self.assertIs(pulsar(self.escena, "reiniciar"), self.escena)


class PruebaPantallas(unittest.TestCase):

    def test_titulo_instrucciones_juego(self):
        titulo = scenes.EscenaTitulo()
        self.assertIs(pulsar(titulo, "reiniciar"), titulo)
        instrucciones = pulsar(titulo, "confirmar")
        self.assertIsInstance(instrucciones, scenes.EscenaInstrucciones)
        self.assertIs(correr(instrucciones, 1), instrucciones)   # espera a Enter
        self.assertIsInstance(pulsar(instrucciones, "confirmar"), scenes.EscenaJuego)

    def test_un_solo_enter_no_salta_las_instrucciones(self):
        escena, _ = main.simular(scenes.EscenaTitulo(), set(), {"confirmar"},
                                 main.PASO * 5.5)
        self.assertIsInstance(escena, scenes.EscenaInstrucciones)

    def test_enter_esta_en_el_teclado(self):
        self.assertEqual(main.PULSADAS[pygame.K_RETURN], "confirmar")
        self.assertEqual(main.PULSADAS[pygame.K_KP_ENTER], "confirmar")

    def test_ganar_lleva_al_zoologico(self):
        e = scenes.EscenaJuego()
        e.policias = []
        e.reglas.creencia = 3
        e.reglas.version = "moto"
        e.reglas.a_salvo = {"lucia", "cj"}
        poner(e, level.SALIDA)
        zoo = pulsar(e, "nada")
        self.assertIsInstance(zoo, scenes.EscenaZoo)
        self.assertEqual(zoo.version, "moto")
        self.assertEqual(zoo.t, 0)
        self.assertIs(correr(zoo, 5), zoo)
        self.assertAlmostEqual(zoo.t, 5)
        self.assertIsInstance(pulsar(zoo, "reiniciar"), scenes.EscenaJuego)

    def test_perder_lleva_a_la_derrota(self):
        e = scenes.EscenaJuego()
        e.policias = []
        e.reglas.tiempo = PASO / 2
        derrota = pulsar(e, "nada")
        self.assertIsInstance(derrota, scenes.EscenaDerrota)
        self.assertEqual(derrota.motivo, e.reglas.motivo)
        self.assertIs(pulsar(derrota, "confirmar"), derrota)
        nueva = pulsar(derrota, "reiniciar")
        self.assertIsInstance(nueva, scenes.EscenaJuego)
        self.assertEqual(nueva.reglas.estado, "jugando")


class PruebaBucle(unittest.TestCase):

    def test_una_pulsacion_se_consume_una_sola_vez(self):
        recibidas = []

        class Espia:
            def actualizar(self, acciones, dt):
                recibidas.append(set(acciones))
                return self

        pulsadas = {"ladron_2"}
        # Fotograma sin ningún paso: la pulsación se guarda
        main.simular(Espia(), set(), pulsadas, main.PASO / 2)
        self.assertEqual(pulsadas, {"ladron_2"})
        # Fotograma con tres pasos: solo el primero la recibe
        main.simular(Espia(), {"usar"}, pulsadas, main.PASO * 3.5)
        self.assertEqual(recibidas, [{"usar", "ladron_2"}, {"usar"}, {"usar"}])
        self.assertEqual(pulsadas, set())


if __name__ == "__main__":
    unittest.main()
