"""Luz de sirena azul y roja con un shader (semanas 10 a 12).

La luz es una lámpara colgada a cierta ALTURA sobre el suelo. Dibujamos un
cuadrado alrededor de ella y, para cada píxel, el shader calcula cuánta luz
le llega (luz difusa de Lambert). Ese color se SUMA a lo que ya estaba
dibujado, así que ilumina el mapa sin taparlo.

Si el shader no compila en la máquina, se usa un respaldo sin shader: un
círculo (GL_TRIANGLE_FAN) que se va haciendo transparente hacia el borde.
"""
import math

from OpenGL.GL import *

from game import config

RADIO = 130.0               # hasta dónde llega la luz (píxeles)
ALTURA = 50.0               # altura de la lámpara sobre el suelo (píxeles)
INTENSIDAD = 0.75           # fuerza de la luz en el centro (0 a 1)
CICLOS_POR_SEGUNDO = 1.0    # 1 ciclo = azul y rojo, o sea 2 cambios por segundo

# El vertex shader se ejecuta una vez por cada esquina del cuadrado.
VERTEX_SHADER = """
#version 120

// Posición del punto en coordenadas del juego. OpenGL la interpola entre
// las esquinas, así cada píxel recibe su propia posición.
varying vec2 posicion;

void main()
{
    // gl_Vertex es lo que mandamos con glVertex2f.
    posicion = gl_Vertex.xy;
    // Dónde cae en la pantalla (usa las matrices de siempre: gluOrtho2D).
    gl_Position = gl_ModelViewProjectionMatrix * gl_Vertex;
}
"""

# El fragment shader se ejecuta una vez por cada píxel del cuadrado.
FRAGMENT_SHADER = """
#version 120

uniform vec2 centro;        // (x, y) de la lámpara
uniform vec3 color;         // color actual de la sirena (0 a 1)
uniform float radio;        // alcance de la luz
uniform float altura;       // altura de la lámpara sobre el suelo
uniform float intensidad;   // fuerza máxima

varying vec2 posicion;      // viene del vertex shader

void main()
{
    // El suelo está en z = 0; la lámpara está más arriba, en z = altura.
    vec3 punto = vec3(posicion, 0.0);
    vec3 lampara = vec3(centro, altura);

    // El suelo es plano y mira hacia arriba (hacia nosotros).
    vec3 normal = vec3(0.0, 0.0, 1.0);

    // Vector unitario que va desde el punto del suelo hacia la lámpara.
    vec3 dir_luz = normalize(lampara - punto);

    // Ley de Lambert: coseno del ángulo entre la normal y la luz.
    // Vale 1 justo debajo de la lámpara y baja cuando la luz llega inclinada.
    float difusa = max(dot(normal, dir_luz), 0.0);

    // Atenuación: 1 en el centro y 0 a partir del radio.
    float distancia = length(posicion - centro);
    float atenuacion = max(1.0 - distancia / radio, 0.0);

    // El alfa dice cuánta luz se suma en este píxel.
    gl_FragColor = vec4(color, difusa * atenuacion * intensidad);
}
"""

# Programa de shader compilado. None = se usa el respaldo.
_programa = None
# Dirección de cada variable "uniform" dentro del programa.
_uniforms = {}


def _compilar(tipo, codigo):
    """Compila un shader; lanza un error con el mensaje de GLSL si falla."""
    shader = glCreateShader(tipo)
    glShaderSource(shader, codigo)
    glCompileShader(shader)
    if not glGetShaderiv(shader, GL_COMPILE_STATUS):
        raise RuntimeError(glGetShaderInfoLog(shader))
    return shader


def iniciar_luces():
    """Compila el shader. Llamar una vez, después de abrir la ventana."""
    global _programa
    _programa = None
    try:
        programa = glCreateProgram()
        glAttachShader(programa, _compilar(GL_VERTEX_SHADER, VERTEX_SHADER))
        glAttachShader(programa, _compilar(GL_FRAGMENT_SHADER, FRAGMENT_SHADER))
        glLinkProgram(programa)
        if not glGetProgramiv(programa, GL_LINK_STATUS):
            raise RuntimeError(glGetProgramInfoLog(programa))
        for nombre in ("centro", "color", "radio", "altura", "intensidad"):
            _uniforms[nombre] = glGetUniformLocation(programa, nombre)
        _programa = programa
    except Exception as error:
        # El juego sigue funcionando, solo que con la luz sencilla.
        print("No se pudo crear el shader de la sirena; se usa el respaldo:", error)


def usa_shader():
    """True si la sirena se dibuja con el shader (False = respaldo)."""
    return _programa is not None


def _color_sirena(t):
    """Color (r, g, b) de 0 a 1 en el instante t: pasa suavemente de azul a rojo."""
    # El coseno va de 1 a -1; con esto "mezcla" va de 0 (azul) a 1 (rojo).
    mezcla = 0.5 - 0.5 * math.cos(2 * math.pi * CICLOS_POR_SEGUNDO * t)
    # Interpolación lineal canal por canal.
    return tuple(
        (azul + (rojo - azul) * mezcla) / 255
        for azul, rojo in zip(config.AZUL_POLICIA, config.ROJO_ALERTA)
    )


def _con_shader(x, y, color):
    """Dibuja un cuadrado de lado 2 * RADIO; el shader le da la forma de luz."""
    glUseProgram(_programa)
    # Se envían los datos al shader.
    glUniform2f(_uniforms["centro"], x, y)
    glUniform3f(_uniforms["color"], *color)
    glUniform1f(_uniforms["radio"], RADIO)
    glUniform1f(_uniforms["altura"], ALTURA)
    glUniform1f(_uniforms["intensidad"], INTENSIDAD)

    glBegin(GL_QUADS)
    glVertex2f(x - RADIO, y - RADIO)
    glVertex2f(x + RADIO, y - RADIO)
    glVertex2f(x + RADIO, y + RADIO)
    glVertex2f(x - RADIO, y + RADIO)
    glEnd()

    glUseProgram(0)   # se vuelve al dibujo normal


def _sin_shader(x, y, color):
    """Respaldo: abanico de triángulos, visible en el centro y transparente al borde."""
    lados = 32
    glBegin(GL_TRIANGLE_FAN)
    glColor4f(*color, INTENSIDAD * 0.7)
    glVertex2f(x, y)
    glColor4f(*color, 0.0)
    # Un punto más que los lados, para cerrar el círculo.
    for i in range(lados + 1):
        angulo = 2 * math.pi * i / lados
        glVertex2f(x + RADIO * math.cos(angulo), y + RADIO * math.sin(angulo))
    glEnd()


def dibujar_sirena(x, y, t):
    """Dibuja la luz centrada en (x, y) en el instante t (segundos), sumada a la escena.
    Al terminar deja OpenGL como estaba (sin shader activo y con la mezcla normal)."""
    color = _color_sirena(t)

    # Mezcla aditiva: resultado = fondo + color_de_la_luz * alfa.
    glBlendFunc(GL_SRC_ALPHA, GL_ONE)

    if usa_shader():
        _con_shader(x, y, color)
    else:
        _sin_shader(x, y, color)

    # Mezcla normal otra vez.
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
