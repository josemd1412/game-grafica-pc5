"""Pruebas del mapa y las colisiones."""
import math
import unittest
from collections import deque

from game import config, level, police

R = config.RADIO_PERSONAJE
L = config.CASILLA


def casilla(punto):
    """(columna, fila) de una posición en píxeles."""
    return (int(punto[0] // L), int(punto[1] // L))


def alcanzables(inicio):
    """BFS: todas las casillas libres a las que se llega desde 'inicio'."""
    origen = casilla(inicio)
    vistas = {origen}
    cola = deque([origen])
    while cola:
        c, f = cola.popleft()
        for nc, nf in ((c + 1, f), (c - 1, f), (c, f + 1), (c, f - 1)):
            if (nc, nf) not in vistas and not level.es_pared(nc * L, nf * L):
                vistas.add((nc, nf))
                cola.append((nc, nf))
    return vistas


def puntos_de_ruta(ruta, paso=2):
    """Posiciones cada 'paso' píxeles a lo largo de la ruta cerrada."""
    for (x0, y0), (x1, y1) in zip(ruta, ruta[1:] + ruta[:1]):
        n = max(1, math.ceil(math.hypot(x1 - x0, y1 - y0) / paso))
        for i in range(n + 1):
            yield (x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n)


class TestMapa(unittest.TestCase):
    def test_dimensiones(self):
        self.assertEqual(len(level.MAPA), config.FILAS)
        for fila in level.MAPA:
            self.assertEqual(len(fila), config.COLUMNAS)
            self.assertTrue(set(fila) <= {"#", ".", ","})

    def test_bordes_y_barra_de_estado(self):
        self.assertEqual(level.MAPA[0], "#" * config.COLUMNAS)
        self.assertEqual(level.MAPA[1], "#" * config.COLUMNAS)
        self.assertEqual(level.MAPA[-1], "#" * config.COLUMNAS)
        for fila in level.MAPA:
            self.assertEqual((fila[0], fila[-1]), ("#", "#"))


class TestColisiones(unittest.TestCase):
    def test_es_pared(self):
        self.assertTrue(level.es_pared(0, 0))
        self.assertTrue(level.es_pared(-1, 100))
        self.assertTrue(level.es_pared(config.ANCHO, 100))
        self.assertTrue(level.es_pared(100, config.ALTO))
        self.assertFalse(level.es_pared(*level.INICIOS["jason"]))

    def test_choca_cerca_del_borde(self):
        # La casilla (1, 2) tiene pared a la izquierda (x < 32).
        y = 2 * L + 16
        self.assertTrue(level.choca(L + R - 1, y, R))
        self.assertFalse(level.choca(L + R, y, R))

    def test_linea_de_vista(self):
        self.assertTrue(level.hay_linea_de_vista(level.INICIOS["jason"], level.INICIOS["cj"]))
        # El muro de la bóveda (columna 8) tapa la vista.
        y = 3 * L + 16
        self.assertFalse(level.hay_linea_de_vista((6 * L + 16, y), (11 * L + 16, y)))


class TestNivel(unittest.TestCase):
    def test_nombres(self):
        self.assertEqual(set(level.INICIOS), {d["nombre"] for d in config.LADRONES})
        self.assertEqual(set(level.PUNTOS), {d["fuente"] for d in config.LADRONES})
        self.assertEqual(len(level.RUTAS), 3)
        self.assertIn(len(level.SIRENAS), (2, 3))

    def test_posiciones_libres(self):
        posiciones = [*level.INICIOS.values(), *level.PUNTOS.values(),
                      level.SALIDA, *level.SIRENAS]
        for x, y in posiciones:
            self.assertFalse(level.choca(x, y, R), (x, y))

    def test_zonas(self):
        def suelo(p):
            c, f = casilla(p)
            return level.MAPA[f][c]
        self.assertEqual(suelo(level.PUNTOS["telefono"]), ".")
        self.assertEqual(suelo(level.PUNTOS["computadora"]), ".")
        self.assertEqual(suelo(level.PUNTOS["vehiculo"]), ",")
        for p in [level.SALIDA, *level.SIRENAS]:
            self.assertEqual(suelo(p), ",")
        # Dos rutas dentro del banco y una en la calle
        zonas = sorted(suelo(ruta[0]) for ruta in level.RUTAS)
        self.assertEqual(zonas, [",", ".", "."])

    def test_punto_en(self):
        for fuente, (x, y) in level.PUNTOS.items():
            self.assertEqual(level.punto_en(x, y), fuente)
            self.assertEqual(level.punto_en(x + 30, y), fuente)
        self.assertIsNone(level.punto_en(*level.INICIOS["jason"]))

    def test_en_salida(self):
        self.assertTrue(level.en_salida(*level.SALIDA))
        self.assertFalse(level.en_salida(*level.INICIOS["jason"]))

    def test_todo_alcanzable(self):
        for nombre, inicio in level.INICIOS.items():
            llega = alcanzables(inicio)
            for destino in [*level.PUNTOS.values(), level.SALIDA]:
                self.assertIn(casilla(destino), llega, (nombre, destino))

    def test_rutas_sin_choques(self):
        for i, ruta in enumerate(level.RUTAS):
            for x, y in puntos_de_ruta(ruta):
                self.assertFalse(level.choca(x, y, R), (i, x, y))

    def test_inicios_fuera_de_la_vista(self):
        # Desde ningún lugar de las rutas se puede ver a un ladrón en su inicio.
        for ruta in level.RUTAS:
            for pos in puntos_de_ruta(ruta):
                for inicio in level.INICIOS.values():
                    cerca = math.dist(pos, inicio) <= config.CONO_RADIO
                    self.assertFalse(cerca and level.hay_linea_de_vista(pos, inicio),
                                     (pos, inicio))

    def test_puntos_vigilados_con_ventanas_libres(self):
        # Balance: durante una partida entera, cada punto de mentira está
        # vigilado a ratos (reto), pero entre una vigilancia y otra siempre
        # quedan al menos 6 s libres (se puede ganar a la primera).
        paso = 1 / 20
        total = round(config.TIEMPO_PARTIDA / paso)
        policias = police.crear_policias()
        vistos = {fuente: 0 for fuente in level.PUNTOS}
        libre = {fuente: 0 for fuente in level.PUNTOS}   # pasos seguidos sin ser visto
        for _ in range(total):
            for p in policias:
                p.actualizar(paso)
            for fuente, punto in level.PUNTOS.items():
                if any(p.ve(*punto) for p in policias):
                    # Acaba de terminar una ventana libre: tiene que haber sido larga
                    if libre[fuente] > 0:
                        self.assertGreaterEqual(libre[fuente] * paso, 6.0, fuente)
                    libre[fuente] = 0
                    vistos[fuente] += 1
                else:
                    libre[fuente] += 1
        for fuente, veces in vistos.items():
            self.assertTrue(0.15 <= veces / total <= 0.35, (fuente, veces / total))


if __name__ == "__main__":
    unittest.main()
