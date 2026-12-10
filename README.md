# Tres Voces

Videojuego del curso de Computación Gráfica, inspirado en la frase **"Tres personas hacen un tigre"**: si tres fuentes repiten la misma mentira, la gente la cree.

Tres ladrones atrapados en un banco deben convencer a la policía de que ya escaparon.

Está hecho en 2D con PyGame y PyOpenGL. Una partida dura como máximo 3 minutos.

## La historia

Es un juego con 3 personajes: Lucia, Jason y CJ (el hacker). La historia es el robo: esquivar a la policía y engañarla haciéndole creer que ya salimos del banco, como si fuéramos los rehenes. El final es una escena en un zoológico, donde hay 1 tigre con todo el dinero.

**Relación con el refrán:** si una persona dice que hay un tigre en la calle, nadie le cree; si lo dicen tres, la gente lo cree. En el juego el "tigre" es la huida falsa: la policía solo se la traga cuando la oye desde tres fuentes distintas y sin contradicciones. Al ganar, toda la ciudad persigue algo inventado y el único tigre de verdad está en el zoológico.

## Requerimientos

- Python 3 (probado con 3.14)
- Una computadora con OpenGL
- `pygame>=2.4` con Python 3.13 o anterior; `pygame-ce>=2.5` con Python 3.14 o posterior, porque `pygame` no publica paquetes para esa versión (`requirements.txt` elige solo)
- `PyOpenGL>=3.1.7`
- `numpy>=1.21`

## Correr el proyecto

Abre una terminal dentro de la carpeta del proyecto.

**Linux**

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python main.py
```

Si falta GLU (error al llamar `gluOrtho2D`), instálalo con el gestor de paquetes: `libglu1-mesa` en Ubuntu/Debian, `glu` en Arch.

**Windows** (PowerShell o CMD)

```bat
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

Si PowerShell no deja activar el entorno, usa CMD.

## Cómo se juega

1. Presiona `Enter` en el título y otra vez en las instrucciones.
2. Controlas **un ladrón a la vez** (`1`, `2`, `3`). Los otros dos están escondidos y la policía no los ve.
3. Lleva a cada ladrón a **su** punto sin que te vean los conos de la policía.

| Tecla | Ladrón | Su punto de mentira | Dónde está | Mantener `E` |
|---|---|---|---|---|
| `1` | Jason, La Voz | Teléfono | Oficina, a la izquierda | 0,5 s |
| `2` | Lucia, La Sombra | Vehículo | En la calle, abajo | 1,5 s |
| `3` | CJ, El Hacker | Computadora | Arriba a la derecha | 3 s |

4. En el punto, elige un cuento (`Z` lancha, `X` moto, `C` helicóptero) y mantén `E`.
5. Los tres deben contar **el mismo cuento**. El juego no te recuerda cuál elegiste primero.
6. Cuando los tres hayan mentido, la policía se va. Lleva a los tres, uno por uno, a la **SALIDA** (en la calle, abajo a la izquierda).

### Reglas

| Situación | Efecto |
|---|---|
| Fuente nueva con el mismo cuento | Creencia +1 (máximo 3) |
| Cambiar de cuento | Sospecha +25 |
| Repetir una fuente ya usada | Sospecha +20 |
| Un policía te ve (el cono se pone rojo) | Sospecha +30 por segundo |
| Nadie te ve | Sospecha −2 por segundo |

Al cambiar de ladrón tienes 1 segundo en el que no sube la sospecha por ser visto (como máximo una vez cada 5 segundos).

- **Ganas** si los tres ladrones llegan a la salida.
- **Pierdes** si la sospecha llega a 100 % o si se acaban los 3 minutos.

## Controles

| Tecla | Acción |
|---|---|
| `Enter` | Avanzar en el título y las instrucciones |
| `WASD` o flechas | Moverse |
| `1` `2` `3` | Cambiar de ladrón |
| `Z` `X` `C` | Elegir versión (lancha, moto, helicóptero) |
| `E` (mantener) | Mentir |
| `R` | Reiniciar la partida (dos veces seguidas mientras juegas) |
| `Esc` | Salir |

## Estructura del código

```
main.py            bucle principal (paso fijo de 1/60 s) y teclado
scenes.py          título, instrucciones, juego, derrota y zoológico
game/              lógica: no dibuja nada
  config.py        tamaños, colores y números de las reglas
  rules.py         creencia, sospecha, tiempo, victoria y derrota
  level.py         mapa, colisiones, línea de vista y rutas
  thief.py         movimiento de los ladrones
  police.py        patrulla y cono de visión
  transforms.py    matrices 3x3 de rotación y traslación
render/            solo dibuja
  canvas.py        ventana OpenGL y proyección 2D
  draw.py          mapa, formas, triangle fan y sprites
  textures.py      PNG a textura OpenGL
  text.py          texto como textura
  lights.py        shader de la sirena
  hud.py           barra de estado
  zoo.py           escena final
assets/sprites/    imágenes de los personajes (PNG)
tests/             pruebas automáticas
demo/              demos sueltas de cada parte gráfica
tools/             script de Blender que genera los sprites
```

La lógica (`game/`) está separada del dibujo (`render/`) y no importa PyGame ni OpenGL, así que se puede probar sin abrir una ventana.

## Temas del curso usados

| Tema | Para qué | Archivo |
|---|---|---|
| Ventana OpenGL y `gluOrtho2D` | Proyección 2D en píxeles | `render/canvas.py` |
| `GL_TRIANGLE_FAN` | Cono de visión, círculos y elipses | `game/police.py`, `render/draw.py`, `render/zoo.py` |
| Matrices de transformación | Rayos del cono y cola del tigre | `game/transforms.py`, `render/zoo.py` |
| `glTranslatef`, `glRotatef` | Colocar y girar sprites | `render/draw.py` |
| Texturas | Personajes y texto | `render/textures.py`, `render/text.py` |
| Shaders GLSL e iluminación difusa (Lambert) | Luces de sirena | `render/lights.py` |
| Mezcla (blending) | Transparencias y suma de luz | `render/canvas.py`, `render/lights.py` |
| Producto punto | Saber si un punto está dentro del cono | `game/police.py` |

## Pruebas

Con el entorno activado, desde la carpeta del proyecto:

```bash
python -m unittest discover tests
```

Son 76 pruebas: reglas, mapa y colisiones, ladrones, policías, matrices y flujo de pantallas. No abren ventana.

Las demos gráficas se ejecutan así, por ejemplo:

```bash
python -m demo.demo_zoo        # también: demo_dibujo, demo_hud, demo_sirena, demo_texto
```

## Sprites

Los PNG ya vienen incluidos en `assets/sprites/`: **para jugar no hace falta generar nada**.

Volver a generarlos con `tools/render_sprites.py` requiere Blender y los modelos 3D originales, que **no están en el repositorio** (hay que descargarlos de los enlaces de abajo).

## Créditos

Modelos 3D, convertidos a imágenes 2D con Blender para este juego:

- [Jason Duval](https://sketchfab.com/3d-models/jason-duval-c9f2a54d84ac4c00a8eaf663076a9b76), de Lil Mesh, [CC-BY 4.0](http://creativecommons.org/licenses/by/4.0/).
- [Lucia Caminos GTA VI](https://sketchfab.com/3d-models/lucia-caminos-gta-vi-2243e9ee634843abbacbc6c1fb5fab18), de zeyadmohabdullah, [CC-BY 4.0](http://creativecommons.org/licenses/by/4.0/).
- [CJ_Animated Gta Character Rigged Game Ready](https://sketchfab.com/3d-models/cj-animated-gta-character-rigged-game-ready-fb56820f65cb4c79824d65ed18aad2f3), de PreciousBrow5463, [CC-BY 4.0](http://creativecommons.org/licenses/by/4.0/).

Proyecto fan académico, sin fines comerciales. Los personajes son propiedad de Rockstar Games.
