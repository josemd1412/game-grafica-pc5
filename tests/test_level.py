import unittest
from collections import deque

from game import config, level


def casilla(punto):
    return (int(punto[0] // config.CASILLA), int(punto[1] // config.CASILLA))


class PruebasNivel(unittest.TestCase):
    def test_filas_iguales(self):
        self.assertTrue(all(len(f) == level.COLUMNAS for f in level.MAPA))

    def test_puntos_libres(self):
        puntos = [level.INICIO, level.BOTIN, level.SALIDA] + sum(level.RUTAS, [])
        for p in puntos:
            self.assertFalse(level.choca(*p, config.RADIO_JUGADOR), p)

    def alcanzables(self):
        vistos = {casilla(level.INICIO)}
        cola = deque(vistos)
        while cola:
            c, f = cola.popleft()
            for n in ((c + 1, f), (c - 1, f), (c, f + 1), (c, f - 1)):
                if n not in vistos and not level.es_pared(*level.centro(*n)):
                    vistos.add(n)
                    cola.append(n)
        return vistos

    def test_todo_alcanzable(self):
        level.porton_abierto = True
        try:
            vistos = self.alcanzables()
        finally:
            level.porton_abierto = False
        self.assertIn(casilla(level.BOTIN), vistos)
        self.assertIn(casilla(level.SALIDA), vistos)
        self.assertIn(casilla(level.TIGRE), vistos)

    def test_porton_cerrado_bloquea_el_zoo(self):
        vistos = self.alcanzables()
        self.assertIn(casilla(level.BOTIN), vistos)
        self.assertNotIn(casilla(level.SALIDA), vistos)
        self.assertTrue(level.es_pared(*level.ENTRADA_ZOO))

    def test_mapa_continuo(self):
        self.assertEqual(level.ESCENARIO, "completo")
        self.assertTrue(all(len(f) == level.COLUMNAS for f in level.MAPA))
        self.assertFalse(level.en_zoo(level.INICIO[1]))
        self.assertTrue(level.en_zoo(level.SALIDA[1]))
        self.assertTrue(level.en_zoo(level.INICIO_ZOO[1]))
        self.assertFalse(level.choca(*level.INICIO_ZOO, config.RADIO_JUGADOR))

    def test_rutas_sin_paredes(self):
        for ruta in level.RUTAS:
            for a, b in zip(ruta, ruta[1:] + ruta[:1]):
                self.assertTrue(level.hay_linea_de_vista(a, b))

    def test_pared_bloquea_la_vista(self):
        self.assertFalse(level.hay_linea_de_vista(level.centro(7, 8), level.centro(7, 10)))


    def test_zoo_alcanzable_y_libre(self):
        level.cambiar("zoo")
        try:
            for p in (level.INICIO, level.SALIDA, level.TIGRE):
                self.assertFalse(level.choca(*p, config.RADIO_JUGADOR), p)
            vistos = {casilla(level.INICIO)}
            cola = deque(vistos)
            while cola:
                c, f = cola.popleft()
                for n in ((c + 1, f), (c - 1, f), (c, f + 1), (c, f - 1)):
                    if n not in vistos and not level.es_pared(*level.centro(*n)):
                        vistos.add(n)
                        cola.append(n)
            self.assertIn(casilla(level.SALIDA), vistos)
            self.assertIn(casilla(level.TIGRE), vistos)
            self.assertFalse(level.cerca_botin(*level.INICIO))
        finally:
            level.cambiar("banco")


if __name__ == "__main__":
    unittest.main()
