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

Abre http://localhost:5173 en Chrome. No funciona en teléfonos.

| Tecla | Para qué |
|---|---|
| **W A S D** y ratón | Caminar y mirar |
| **E** | Hablar, recoger y abrir |
| **J** | Ver qué falta hoy |
| **Tab** | Morral |
| **M** | Mapa de la ciudad |
| **V** | Primera o tercera persona |

Las demás están en el menú **Controles**.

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
