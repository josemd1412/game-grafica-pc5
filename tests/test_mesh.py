"""Pruebas del lector de OBJ (render/mesh.leer_obj). No abren ventana ni usan OpenGL."""
import os
import tempfile
import unittest

from render import mesh


MTL = """newmtl piel
Kd 1 1 1
map_Kd piel.png

newmtl sin_textura
Kd 1 0 0
"""

# Un quad con normales y UV, un triángulo con índices negativos y sin normales,
# y un triángulo "v//vn" con un material sin textura.
OBJ = """mtllib prueba.mtl
v 0 0 0
v 1 0 0
v 1 0 1
v 0 0 1
vt 0 0
vt 1 0
vt 1 1
vt 0 1
vn 0 1 0
usemtl piel
f 1/1/1 2/2/1 3/3/1 4/4/1
v 0 0 0
v 0 0 2
v 2 0 0
f -3/1 -2/2 -1/3
usemtl sin_textura
f 1//1 2//1 3//1
"""


class TestLeerObj(unittest.TestCase):
    def setUp(self):
        self.carpeta = tempfile.TemporaryDirectory()
        with open(os.path.join(self.carpeta.name, "prueba.mtl"), "w") as f:
            f.write(MTL)
        self.ruta = os.path.join(self.carpeta.name, "prueba.obj")
        with open(self.ruta, "w") as f:
            f.write(OBJ)
        self.partes = dict(mesh.leer_obj(self.ruta))

    def tearDown(self):
        self.carpeta.cleanup()

    def test_partes_por_textura(self):
        png = os.path.join(self.carpeta.name, "piel.png")
        self.assertEqual(set(self.partes), {png, None})
        # quad (2 triángulos) + triángulo negativo = 3 triángulos con textura
        self.assertEqual(len(self.partes[png]), 9)
        self.assertEqual(len(self.partes[None]), 3)

    def test_quad_en_abanico(self):
        png = os.path.join(self.carpeta.name, "piel.png")
        posiciones = [v[:3] for v in self.partes[png][:6]]
        self.assertEqual(posiciones, [(0, 0, 0), (1, 0, 0), (1, 0, 1),
                                      (0, 0, 0), (1, 0, 1), (0, 0, 1)])
        self.assertEqual(self.partes[png][2][3:5], (1.0, 1.0))     # UV de la esquina 3

    def test_indices_negativos(self):
        png = os.path.join(self.carpeta.name, "piel.png")
        posiciones = [v[:3] for v in self.partes[png][6:9]]
        self.assertEqual(posiciones, [(0, 0, 0), (0, 0, 2), (2, 0, 0)])

    def test_normal_calculada(self):
        png = os.path.join(self.carpeta.name, "piel.png")
        # (0,0,0) -> (0,0,2) -> (2,0,0): el producto cruz apunta hacia +y
        for v in self.partes[png][6:9]:
            self.assertEqual(v[5:8], (0.0, 1.0, 0.0))

    def test_normal_leida_y_uv_por_defecto(self):
        for v in self.partes[None]:
            self.assertEqual(v[3:5], (0.0, 0.0))
            self.assertEqual(v[5:8], (0.0, 1.0, 0.0))


if __name__ == "__main__":
    unittest.main()
