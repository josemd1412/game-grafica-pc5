"""Iluminación con un shader GLSL 1.20 sencillo (semana 12: luz difusa de Lambert).

Color final = textura x (ambiente + luz del sol x Lambert + luz de sirena).
Lambert: cuanto más de frente le da la luz a una cara, más clara se ve (dot(normal, luz)).
Si el shader no compila, crear() devuelve None y el mundo se dibuja sin él.
"""
from OpenGL.GL import *
from OpenGL.GL import shaders


VERTEX = """
#version 120
varying vec3 normal;     // normal de la cara (el mundo no se rota, así que ya está en coordenadas del mundo)
varying vec3 posicion;   // posición del vértice en el mundo
varying float distancia; // distancia a la cámara, para la niebla

void main() {
    normal = gl_Normal;
    posicion = gl_Vertex.xyz;
    vec4 ojo = gl_ModelViewMatrix * gl_Vertex;
    distancia = length(ojo.xyz);
    gl_TexCoord[0] = gl_MultiTexCoord0;
    gl_FrontColor = gl_Color;
    gl_Position = gl_ProjectionMatrix * ojo;
}
"""

FRAGMENT = """
#version 120
varying vec3 normal;
varying vec3 posicion;
varying float distancia;

uniform sampler2D textura;
uniform float tiempo;
uniform float alarma;    // 1.0 si ya se robó el dinero
uniform float brillo;    // 0.0 = recibe luz, 1.0 = brilla por sí mismo (neón)

const vec3 LUZ_DIR = normalize(vec3(0.6, 0.55, 0.35)); // hacia donde está el sol
const vec3 LUZ_COLOR = vec3(1.0, 0.62, 0.45);          // sol de atardecer
const vec3 AMBIENTE = vec3(0.34, 0.28, 0.50);          // luz morada que llega de todas partes
const vec3 COLOR_NIEBLA = vec3(0.17, 0.09, 0.30);

void main() {
    vec4 base = texture2D(textura, gl_TexCoord[0].st) * gl_Color;
    vec3 n = normalize(normal);

    // Luz difusa de Lambert
    float lambert = max(dot(n, LUZ_DIR), 0.0);
    vec3 luz = AMBIENTE + LUZ_COLOR * lambert;

    // Sirena: alterna azul y roja; se nota mucho en la calle y poco dentro del banco
    float pulso = sin(tiempo * 7.0);
    float calle = smoothstep(26.0, 29.0, posicion.z);
    vec3 color_sirena = mix(vec3(1.0, 0.15, 0.15), vec3(0.2, 0.4, 1.0), step(0.0, pulso));
    vec3 dir_sirena = normalize(vec3(-sign(pulso), 0.4, 0.0));
    float lambert_sirena = 0.35 + 0.65 * max(dot(n, dir_sirena), 0.0);
    luz += alarma * color_sirena * lambert_sirena * (0.12 + 0.75 * calle) * (0.4 + 0.6 * abs(pulso));

    vec3 color = mix(base.rgb * luz, base.rgb * 1.25, brillo);

    // Niebla: lo lejano se funde con el morado y da sensación de profundidad
    float niebla = clamp(1.0 - exp(-distancia * 0.018), 0.0, 0.85);
    gl_FragColor = vec4(mix(color, COLOR_NIEBLA, niebla * (1.0 - brillo * 0.6)), base.a);
}
"""


class Luces:
    """El programa compilado y sus variables (uniforms)."""

    def __init__(self, programa):
        self.programa = programa
        self.sitio = {n: glGetUniformLocation(programa, n)
                      for n in ("textura", "tiempo", "alarma", "brillo")}

    def usar(self, tiempo, alarma):
        glUseProgram(self.programa)
        glUniform1i(self.sitio["textura"], 0)
        glUniform1f(self.sitio["tiempo"], tiempo)
        glUniform1f(self.sitio["alarma"], 1.0 if alarma else 0.0)
        glUniform1f(self.sitio["brillo"], 0.0)

    def brillo(self, valor):
        """0 = objeto normal, 1 = luz propia (neón, bolsas de dinero)."""
        glUniform1f(self.sitio["brillo"], valor)


def crear():
    """Compila el shader. Devuelve Luces, o None si algo falla."""
    try:
        programa = shaders.compileProgram(
            shaders.compileShader(VERTEX, GL_VERTEX_SHADER),
            shaders.compileShader(FRAGMENT, GL_FRAGMENT_SHADER))
        return Luces(programa)
    except Exception as error:      # sin shader el juego sigue, solo con menos luces
        print("Aviso: el shader no compiló, se dibuja sin iluminación:", error)
        return None
