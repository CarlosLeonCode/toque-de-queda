# Toque de queda

![Portada: el papá de espaldas en una calle de La Candelaria](prototype/public/portada.webp)

Juego de zombies para navegador, ambientado en Bogotá. Un padre sale a buscar comida, esconde lo que le pasa a su hija y decide a quién le da la única dosis. Los edificios se modelaron a partir de los reales.

| | |
|---|---|
| **Tipo** | Supervivencia, sigilo e historia, en tercera o primera persona |
| **Duración** | De dos a tres horas, con dos finales |
| **Dónde se juega** | En el navegador, con teclado y ratón |
| **Idioma** | Español |
| **Hecho con** | TypeScript, three.js y Blender |
| **Autor** | CarlosLeonCode |

## Jugarlo en tu computador

Necesitas [Node.js](https://nodejs.org) 22.12 o más nuevo.

```bash
npm --prefix prototype install
npm --prefix prototype run dev
```

Abre http://localhost:5173/game en Chrome, con la aceleración por hardware activada. No funciona en teléfonos.

| Tecla | Para qué |
|---|---|
| **W A S D** y ratón | Caminar y mirar |
| **E** | Hablar, recoger y abrir |
| **J** | Ver qué falta hoy |
| **Tab** | Morral |
| **M** | Mapa de la ciudad |
| **V** | Primera o tercera persona |

Las demás están en el menú **Controles**.

## Modo desarrollo

Sirve para saltar a cualquier día o zona, volar sobre los mapas y ver los modelos uno por uno. Con el juego corriendo (`npm --prefix prototype run dev`), abre una de estas direcciones:

| Dirección | Qué abre |
|---|---|
| http://localhost:5173/ | La **página de presentación** del juego |
| http://localhost:5173/game | El juego, como lo ve quien juega |
| http://localhost:5173/game?dev | El juego con el **panel de prueba** |
| http://localhost:5173/muestra | El **mapa de prueba**, con todos los modelos |

`/dev` y `/?dev` también llevan al panel de prueba.

### El panel de prueba

Aparece al lado de la portada. Mientras juegas, vuelve con **Esc**. Usa una partida aparte, así que no toca la tuya.

| Grupo | Para qué |
|---|---|
| **Ver los mapas** | Cámara libre, para mirar una zona desde arriba o desde cualquier ángulo |
| **Empezar en el día** | Salta al Día 0, a cualquiera del 23 al 32 o al momento antes del final |
| **Ir a una zona** | Viaja aunque la historia todavía no la haya abierto |
| **Ayudas** | Infectados quietos, caminar rápido, curarse y recibir lo que pide el día |
| **Hora del día** | Tarde, atardecer o noche |
| **Atuendos, luces, radio y botín** | Ponerse, prender, oír o recibir cualquier objeto |
| **Fallas marcadas con P** | La lista de lo que marcaste, lista para copiar en un *issue* |

| Tecla | Qué hace |
|---|---|
| **G** | Entra a la cámara libre y sale de ella. Sus teclas se ven en pantalla |
| **P** | Marca una falla, con el día, la zona y el punto exacto |
| **T** | En la calle de La Candelaria, cambia entre el Día 0 y la invasión |
| **F3** | Muestra los cuadros por segundo. También funciona sin `?dev` |

**G**, **P** y **T** esperan a que terminen las escenas y los diálogos.

También se puede ir directo a un día desde la dirección: http://localhost:5173/game?dev&dia=24. Con `dia=0` empieza desde el principio, y con `dia=final`, antes de elegir el final.

La [guía de pruebas](GUIA-DE-PRUEBAS.md) explica cada botón y qué revisar en cada zona.

### El mapa de prueba

Los botones de arriba llevan a cada grupo de modelos. Haz clic para mirar con el ratón.

| Tecla | Qué hace |
|---|---|
| **W A S D**, **Mayús**, **Espacio** y **C** | Caminar, correr, saltar y agacharse |
| **E** | Abrir puertas y oír las armas |
| **R** | Oír el motor del vehículo que tienes cerca |
| **T** | Sol o nublado |
| **M** | Silenciar el sonido |

### Antes de enviar un cambio

```bash
npm --prefix prototype run check
python3 prototype/tools/check_repo.py
npm --prefix prototype run build
```

El primero revisa los tipos; el segundo, las reglas del repositorio, y el tercero construye en `prototype/dist` la versión para publicar. Esa versión no incluye el panel ni el mapa de prueba.

- **Al guardar un archivo de `prototype/src`, la página se recarga sola.**
- **Si el puerto 5173 está ocupado, el juego no arranca:** cierra el otro servidor primero.
- **En desarrollo no se envían estadísticas,** y no hace falta ninguna clave.

## La historia

Está completa en [HISTORIA.md](HISTORIA.md): los personajes, cada día y los finales. Si todavía no lo has jugado, juega primero.

## Colaborar

Toda ayuda sirve, también jugar y contar qué falló. Tres cosas antes de empezar:

1. **La estética no se cambia:** ni el estilo, ni el menú, ni lo que ya está modelado. Si quieres proponerlo, abre un *issue* y el autor lo revisa.
2. **Todo lo nuevo es parte de la historia** y la enriquece. Nada obsceno ni que no tenga que ver con ella.
3. **Cada *pull request* explica** qué se hizo, qué se agregó y cómo se ve, con imágenes.

Las reglas completas están en [CONTRIBUTING.md](CONTRIBUTING.md). Hay un [código de conducta](CODE_OF_CONDUCT.md).

## Estado

La historia se juega entera, pero falta probarla de corrido. Lo pendiente y las fallas conocidas están en [AGENTS.md](AGENTS.md); el diseño, en [design/](design/).

## Licencia

**Código disponible, uso no comercial.** Se puede jugar, ver, compartir y modificar, pero nadie puede ganar dinero con él. Por esa condición no es *open source* según la [definición oficial](https://opensource.org/osd).

- Código: PolyForm Noncommercial 1.0.0
- Modelos, historia, textos y sonidos propios: CC BY-NC-SA 4.0

El detalle está en [LICENCIA.md](LICENCIA.md). El material de otras personas conserva su licencia y está en [CREDITS.md](CREDITS.md).
