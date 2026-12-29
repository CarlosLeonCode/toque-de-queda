# Toque de queda

![Portada: el papá de espaldas en una calle de La Candelaria](prototype/public/portada.webp)

Juego de zombies para navegador, ambientado en Bogotá. Un padre sale a buscar comida, esconde lo que le pasa a su hija y decide a quién le da la única dosis. Dura de dos a tres horas, tiene dos finales y los edificios se modelaron a partir de los reales.

## Jugarlo en tu computador

Necesitas [Node.js](https://nodejs.org) 22.12 o más nuevo.

```bash
npm --prefix prototype install
npm --prefix prototype run dev
```

Abre http://localhost:5173 en Chrome. Se juega con teclado y ratón, no en teléfonos.

| Tecla | Para qué |
|---|---|
| **W A S D** y ratón | Caminar y mirar |
| **E** | Hablar, recoger y abrir |
| **J** | Ver qué falta hoy |
| **Tab** | Morral |
| **M** | Mapa de la ciudad |
| **V** | Primera o tercera persona |

Las demás están en el menú **Controles**.

## Colaborar

Toda ayuda sirve, también jugar y contar qué falló. En [CONTRIBUTING.md](CONTRIBUTING.md) está qué cambios se admiten, cuáles no y cómo enviarlos. Hay un [código de conducta](CODE_OF_CONDUCT.md).

## Estado

La historia se juega entera, pero falta probarla de corrido. Lo pendiente y las fallas conocidas están en [AGENTS.md](AGENTS.md); el diseño, en [design/](design/).

## Licencia

**Código disponible, uso no comercial.** Se puede jugar, ver, compartir y modificar, pero nadie puede ganar dinero con él. Por esa condición no es *open source* según la [definición oficial](https://opensource.org/osd).

- Código: PolyForm Noncommercial 1.0.0
- Modelos, historia, textos y sonidos propios: CC BY-NC-SA 4.0

El detalle está en [LICENCIA.md](LICENCIA.md). El material de otras personas conserva su licencia y está en [CREDITS.md](CREDITS.md).
