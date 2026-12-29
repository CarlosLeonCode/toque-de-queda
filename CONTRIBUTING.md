# Cómo colaborar

Gracias por ayudar. No hace falta programar: jugar y contar con detalle qué falló ya sirve mucho.

## Reportar una falla

1. Abre http://localhost:5173/?dev, que permite saltar a cualquier día o zona.
2. Cuando veas la falla, oprime **P**. Queda guardado el día, la zona y el punto exacto.
3. En el panel, usa **Copiar todas** y pega el resultado en un *issue*, con una captura y tu navegador.

Todo lo que hace ese modo está en [GUIA-DE-PRUEBAS.md](GUIA-DE-PRUEBAS.md). Cuenta partes de la historia.

## Proponer un cambio

1. Si es grande, o toca la historia o el aspecto, abre primero un *issue* para acordarlo.
2. Haz una copia (*fork*) y una rama por cambio.
3. Comprueba que compile: `npm --prefix prototype run build`.
4. Juégalo en primera y en tercera persona.
5. Abre el *pull request* y cuenta qué cambia, cómo lo probaste y qué no probaste.

Los mensajes de los commits siguen [Conventional Commits](https://www.conventionalcommits.org/es/v1.0.0/), por ejemplo `fix: keep the infected out of the church`.

## Reglas del proyecto

| Tema | Regla |
|---|---|
| **Idiomas** | Textos del juego y documentos en español neutro. Código y comentarios en inglés |
| **Aspecto** | Low-poly, colores planos, sin texturas. Modelos propios, no de tiendas |
| **Edificios** | Los reales de Bogotá. Las fotos se miran, pero no se calcan ni se suben |
| **Marcas** | Parodiadas, sin logos |
| **Sonidos** | Grabaciones reales, de preferencia CC0. Se anotan en `CREDITS.md` en el mismo cambio |
| **Rendimiento** | 60 cuadros por segundo. Cada `.bin` de zona, por debajo de 16 MB |

Las decisiones firmes y las reglas técnicas están en [AGENTS.md](AGENTS.md). Si usas un asistente de IA, ese archivo es su punto de partida.

## Dónde está cada cosa

| Carpeta | Qué hay | Qué se necesita |
|---|---|---|
| `prototype/src/` | El juego, en TypeScript y three.js | Node.js |
| `design/` | Historia, mapa y reglas | Nada |
| `art/src/` | Scripts que construyen los modelos | Blender 5.1 |
| `prototype/tools/` | Scripts que construyen los niveles, con su luz, y los sonidos | Blender 5.1 o Python 3 |
| `prototype/public/` | Niveles, modelos y sonidos ya hechos. No se editan a mano | Nada |

### Modelos y niveles

Los archivos de Blender (`.blend`) no están en el repositorio: cada uno se crea con su script. Por ejemplo, el taxi:

```bash
blender --background --factory-startup --python art/src/taxi.py
```

Calcular la luz de un nivel puede tardar bastante. Si tu cambio lo necesita y no puedes hacerlo, dilo en el *pull request*.

## Licencia de lo que aportas

Al enviar un cambio aceptas que se publique con las licencias del proyecto, que no permiten ganar dinero con él: PolyForm Noncommercial 1.0.0 para el código y CC BY-NC-SA 4.0 para lo demás. Sigues siendo autor de lo tuyo. Envía solo material propio o con una licencia compatible.
