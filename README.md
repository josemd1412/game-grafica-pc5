# Tres Balas

Videojuego del curso de Computación Gráfica inspirado en el refrán **"Tres personas hacen un tigre"**.

Es un juego de disparos en 3D y en tercera persona, como GTA VI: la cámara va detrás del hombro del ladrón y se ve su modelo. Está hecho con PyGame y PyOpenGL. Tres ladrones con máscara de tigre roban un banco y tienen que escapar de tres policías con solo tres balas cada uno. Una partida dura como máximo 3 minutos.

## La historia y el refrán

Jason, Lucia y CJ entran a robar la bóveda de un banco. Suena la alarma, la policía los rodea y la única salida es cruzar a pie el **zoológico** que está al otro lado de la calle. Ahí descubren que **un tigre anda suelto** y los ataca.

El refrán chino dice que si una sola persona cuenta que hay un tigre en el mercado nadie le cree, pero si lo cuentan tres, todos lo creen. En el juego todo va de a tres: tres ladrones, tres balas, tres policías. Al escapar por el zoológico con un tigre suelto, tres testigos juran que "fue un tigre". Como lo dicen tres, la ciudad lo cree: el final muestra el zoológico, con el único tigre de verdad junto al diamante, y el titular **"Tres testigos lo confirman: un tigre robó el banco"**.

## Requisitos

- Python 3 (probado con 3.14)
- Una computadora con OpenGL
- `pygame>=2.4` con Python 3.13 o anterior; `pygame-ce>=2.5` con Python 3.14 o posterior, porque `pygame` no publica paquetes para esa versión (`requirements.txt` elige solo)
- `PyOpenGL>=3.1.7`
- `numpy>=1.21`

## Instalar y ejecutar

Abre una terminal dentro de la carpeta del proyecto.

**Linux**

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python main.py
```

Si falta GLU (error al llamar `gluPerspective` o `gluOrtho2D`), instálalo con el gestor de paquetes: `libglu1-mesa` en Ubuntu/Debian, `glu` en Arch.

**Windows** (PowerShell o CMD)

```bat
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

Si PowerShell no deja activar el entorno, usa CMD.

## Cómo se juega

1. Pulsa `Enter` en el título y otra vez en las instrucciones.
2. Empiezas en la entrada del banco. Rodea la pared que tienes enfrente, cruza el salón y entra a la **bóveda** por el aro de neón.
3. Junto al diamante aparece "E: tomar el diamante". Pulsa `E`: suena la alarma y las luces de sirena se encienden.
4. Al tomar el diamante se abre el **portón del zoológico**, al final de la calle (tiene un rayo turquesa que se ve desde lejos). Es un solo mapa: cruzas la calle y entras caminando.
5. Ya en el **zoológico**: Un tigre anda suelto: si te ve te persigue y da zarpazos. Cruza hasta el **portón de salida**, al fondo (también tiene un rayo de luz).

El objetivo actual siempre está arriba al centro y parpadea en el minimapa (arriba a la derecha).

### Reglas

| Regla | Valor |
|---|---|
| Ladrones (son tus vidas) | 3: Jason, luego Lucia, luego CJ |
| Balas por ladrón | 3, sin recarga |
| Disparos que aguanta un ladrón | 3 |
| Disparos para derribar a un policía | 1 a la cabeza o 2 al cuerpo |
| Policías | 3: uno en el salón, uno frente a la bóveda y uno en la calle |
| Tigre (zoológico) | Aguanta 4 disparos (a la cabeza cuentan doble); es un poco más lento que tú; un zarpazo cada 1,2 s quita 1 de vida |
| Visión del policía | 12 m, 90° en total, y ninguna pared en medio |
| Disparo del policía | tras verte 1 s; luego uno cada 1,5 s; acierta el 70 % |
| Tiempo | 3 minutos |

- La cámara no atraviesa paredes: si hay un muro detrás del ladrón, se acerca.
- Un policía que te ve se detiene, te apunta y muestra un **"!"** rojo; en el minimapa su punto pasa de azul a rojo. Si le das al cuerpo y no cae, se gira hacia ti.
- Cuando un ladrón cae, entra el siguiente por la puerta del banco con vida y balas llenas, y nadie le acierta durante 2 segundos. El diamante se conserva y los policías derribados no vuelven.
- Sin balas todavía puedes escapar corriendo. No hace falta derribar a nadie.
- **Ganas** si, con el diamante, cruzas el zoológico hasta la salida del fondo.
- **Pierdes** si caen los tres ladrones o se acaba el tiempo.

### Controles

| Tecla | Acción |
|---|---|
| Mouse | Mirar y girar la cámara alrededor del ladrón (queda encerrado en la ventana durante la partida) |
| `W` `A` `S` `D` | Moverse (`A` y `D` caminan de lado) |
| Flecha arriba / abajo | Avanzar / retroceder |
| Flecha izquierda / derecha | Girar (por si el mouse no funciona) |
| Clic derecho (mantener) | Apuntar: la cámara se acerca al hombro |
| Clic izquierdo | Disparar (la bala va justo a la mira del centro) |
| `E` | Tomar el diamante |
| `Enter` | Avanzar en el título y las instrucciones; jugar otra vez en las pantallas finales |
| `R` | Reiniciar. En plena partida hay que pulsarla **dos veces** en menos de 2 segundos (está junto a la `E`); en las pantallas finales basta una |
| `Esc` | Salir del juego (en plena partida, dos veces en menos de 2 s) |
| `Espacio` | Saltar (unos 0,9 m; no hay doble salto) |

Como en GTA, el mouse mueve la cámara y `W A S D` mueven al ladrón **respecto a la cámara**: el cuerpo se gira hacia donde camina (con `S` se da la vuelta y corre hacia la cámara). Al apuntar (clic derecho) o disparar, mira adonde apunta la mira.

| `M` | Silenciar o volver a poner la música |

## Estructura del código

```
main.py            bucle principal (paso fijo de 1/60 s), teclado y mouse
scenes.py          título, instrucciones, juego (banco → zoológico), derrota y final; une lógica y dibujo
game/              lógica: no importa pygame ni OpenGL
  config.py        números de las reglas, tamaños y colores
  level.py         mapa en rejilla, colisiones, línea de vista y rutas de patrulla
  player.py        ladrón: mirar (yaw, pitch) y caminar con colisiones
  police.py        policías: patrulla, visión, disparo y vida
  shooting.py      rayo del disparo desde el hombro contra paredes y policías
  rules.py         balas, vida, ladrones, botín, tiempo, victoria y derrota
  tiger.py         el tigre suelto: ronda, persigue rodeando paredes (BFS) y ataca
  transforms.py    matrices 3x3 de rotación y traslación (cola del tigre del zoológico 2D de respaldo)
render/            dibujo: solo lee el estado
  canvas.py        ventana; modo 3D (perspectiva) y modo 2D (HUD y menús)
  camera.py        cámara en tercera persona con colisión y gluLookAt
  world.py         los dos escenarios (banco y zoológico); texturas generadas
  lights.py        shader GLSL: luz de Lambert, sirena y niebla
  actors.py        policías y ladrón con modelos OBJ animados por cuadros; cubos de respaldo
  mesh.py          cargador de mallas OBJ con texturas
  hud.py           mira, balas, vida, tiempo, objetivo y minimapa
  zoo.py           escena final del zoológico en 3D
  draw.py          formas 2D: rectángulos, círculos y sprites
  text.py          texto como textura
  textures.py      imagen a textura OpenGL
assets/sprites/    imágenes de los personajes (PNG) para el título y la derrota
assets/modelos/    modelos 3D en OBJ: policía (cuadros de animación), revólver, diamante, tigre y ladrones
tests/             pruebas automáticas
tools/             scripts de Blender: sprites y conversión de modelos a OBJ
```

La lógica (`game/`) trabaja en el plano (x, z) en metros; la altura solo existe al dibujar. Como no importa PyGame ni OpenGL, se puede probar sin abrir una ventana. `render/` solo lee ese estado y lo dibuja.

## Temas del curso usados

| Tema | Para qué | Archivo |
|---|---|---|
| Proyección en perspectiva (`gluPerspective`) y ortográfica (`gluOrtho2D`) | Mundo 3D y HUD 2D en la misma ventana | `render/canvas.py` |
| Cámara con yaw, pitch y `gluLookAt` | Tercera persona: el ojo va detrás del hombro y se acerca al apuntar | `game/player.py`, `render/camera.py` |
| Vectores (coordenadas esféricas, recorrido de una recta) | Dirección de la mirada, colisión de la cámara con paredes, disparo que sigue la mira | `game/shooting.py`, `render/camera.py` |
| Prueba de profundidad | Lo cercano tapa lo lejano | `render/canvas.py` |
| Modelado con cubos y quads | Paredes, pisos, portón y jaulas del zoológico, figuras de respaldo | `render/world.py`, `render/actors.py` |
| Modelado jerárquico (`glPushMatrix`, `glTranslatef`, `glRotatef`, `glScalef`) | Colocar y girar policías y ladrón; figura de cubos con piernas que cuelgan de la cadera | `render/actors.py` |
| Carga de mallas OBJ (como `LoadMesh` de las semanas 11 y 12) | Policía, diamante, tigre y ladrones, con sus texturas del `.mtl` | `render/mesh.py` |
| Animación por cuadros (cambiar de display list) | El policía camina, apunta, dispara y cae; el ladrón está quieto, camina o apunta | `render/actors.py` |
| Iluminación fija de OpenGL (`GL_LIGHTING`, `GL_LIGHT0`, `GL_NORMALIZE`) | Modelos que giran (sus normales giran con la MODELVIEW) y zoológico 3D | `render/actors.py`, `render/zoo.py` |
| Shaders GLSL e iluminación difusa (Lambert) | Luz del atardecer en el escenario, sirena roja y azul, niebla | `render/lights.py` |
| Texturas y `glTexCoord` | Texturas generadas con numpy (paredes, pisos, edificios, pasto); texturas de los modelos; personajes y texto | `render/world.py`, `render/zoo.py`, `render/mesh.py`, `render/textures.py`, `render/text.py` |
| Display lists | El escenario y cada modelo OBJ se graban una vez y se reutilizan | `render/world.py`, `render/mesh.py`, `render/zoo.py` |
| Cuádricas GLU (`gluSphere`, `gluCylinder`) | Halo del diamante, haces de luz, barrotes y árboles | `render/world.py`, `render/zoo.py` |
| Mezcla (blending) | Transparencias, sombra del ladrón y luces que se suman | `render/canvas.py`, `render/world.py`, `render/actors.py` |
| `GL_TRIANGLE_FAN`, `GL_TRIANGLE_STRIP` y `GL_QUAD_STRIP` | Sol, cielo en degradado, círculos y aro bajo el ladrón | `render/world.py`, `render/draw.py`, `render/actors.py`, `render/zoo.py` |
| Transformaciones y animación (`glTranslatef`, `glRotatef`) | El tigre camina y se da la vuelta en la jaula; la cámara recorre el zoológico | `render/zoo.py` |
| Rayos | Disparo, visión de los policías y colisiones | `game/shooting.py`, `game/police.py`, `game/level.py` |

## Pruebas

Con el entorno activado, desde la carpeta del proyecto:

```bash
python -m unittest discover tests
```

Son 108 pruebas: reglas, mapa y colisiones, jugador, policías, disparo, cámara en tercera persona (nunca dentro de una pared; la mira y el rayo coinciden), cargador OBJ, matrices y flujo de pantallas (ganar, perder, reiniciar, menús). No abren ventana.

## Sprites y modelos

Los PNG de `assets/sprites/` y los OBJ de `assets/modelos/` ya vienen incluidos: **para jugar no hace falta generar nada**. Si faltan los cuadros animados de un ladrón, se dibuja su modelo quieto con un balanceo al caminar; si falta un modelo, el juego dibuja una figura de cubos en su lugar (y el zoológico, su versión 2D).

Volver a generarlos (`blender --background --python tools/render_sprites.py` o `tools/convertir_modelos.py`) requiere Blender y los modelos originales, que **no están en el repositorio**.

## Créditos

Modelos 3D, convertidos con Blender para este juego:

- [Jason Duval](https://sketchfab.com/3d-models/jason-duval-c9f2a54d84ac4c00a8eaf663076a9b76), de Lil Mesh, [CC-BY 4.0](http://creativecommons.org/licenses/by/4.0/).
- [Lucia Caminos GTA VI](https://sketchfab.com/3d-models/lucia-caminos-gta-vi-2243e9ee634843abbacbc6c1fb5fab18), de zeyadmohabdullah, [CC-BY 4.0](http://creativecommons.org/licenses/by/4.0/).
- [CJ_Animated Gta Character Rigged Game Ready](https://sketchfab.com/3d-models/cj-animated-gta-character-rigged-game-ready-fb56820f65cb4c79824d65ed18aad2f3), de PreciousBrow5463, [CC-BY 4.0](http://creativecommons.org/licenses/by/4.0/).

- Policía: *The Amazing Spider-Man 2* (móvil), Gameloft. Revólver Colt Python y joya azul: *Resident Evil: Deadly Silence* (DS), Capcom. Tigre: *Ōkami HD*, Capcom. Obtenidos de The Models Resource.

- Texturas del mapa, tigre animado (6 animaciones) y efectos (fogonazo, chispas, zarpazo, polvo, sombra, huellas): paquete de recursos propio del equipo, generado por código (`assets/texturas/`, `assets/modelos/tigre_anim/`, `assets/efectos/`).
- Música de fondo: "Flower In A Hurricane", de Justice, Tame Impala y SZA.

Proyecto fan académico, sin fines comerciales y de uso privado para el curso. Los personajes y modelos son propiedad de Rockstar Games, Gameloft/Marvel y Capcom.
