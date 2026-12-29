# Cómo colaborar

Gracias por ayudar. No hace falta programar: jugar y contar con detalle qué falló ya sirve mucho.

| Quiero… | Empiezo por… |
|---|---|
| Contar una falla | [Reportar una falla](#reportar-una-falla) |
| Arreglar algo | [Qué cambios se admiten](#qué-cambios-se-admiten) |
| Proponer algo nuevo | Un *issue* de idea, antes de programar |
| Saber de qué trata el juego | [La historia](HISTORIA.md), que cuenta también los finales |

Al participar aceptas el [código de conducta](CODE_OF_CONDUCT.md).

## Reportar una falla

1. Abre http://localhost:5173/game?dev, que permite saltar a cualquier día o zona.
2. Cuando veas la falla, oprime **P**. Queda guardado el día, la zona y el punto exacto.
3. En el panel, usa **Copiar todas** y pega el resultado en un *issue* de falla, con una captura.

Todo lo que hace ese modo está en [GUIA-DE-PRUEBAS.md](GUIA-DE-PRUEBAS.md). Cuenta partes de la historia. Si jugaste la versión publicada, que no trae ese modo, basta con el día, el lugar y una captura.

## Qué cambios se admiten

### Sí, envíalos directamente

- Arreglos de fallas, sobre todo las conocidas de [AGENTS.md](AGENTS.md).
- Mejor rendimiento: menos memoria, menos descarga, equipos modestos.
- Que funcione mejor en Firefox, Safari y otros navegadores.
- Accesibilidad: cambiar teclas, tamaño del texto, contraste, avisos visuales de los sonidos. Si cambia cómo se ve algo, va como una opción que empieza apagada.
- Correcciones de textos, documentos y créditos.

### Primero un *issue*

Espera la respuesta antes de empezar, para no perder tu trabajo:

- Modelos, personajes, accesorios, objetos o vehículos nuevos.
- Mecánicas o acertijos nuevos.
- Edificios y calles más fieles a los reales. Di con qué los comparaste.
- Zonas o ciudades nuevas.
- Cambios en los controles.
- Traducciones: hoy los textos no están preparados para varios idiomas.
- Dependencias nuevas, o cambios grandes en la organización del código.
- **Reconstruir un nivel.** Dos versiones de un mismo nivel no se pueden mezclar, así que solo una persona trabaja en cada uno.

### Lo que no se cambia

Esto ya está decidido y le da identidad al juego:

| Qué | Cómo se queda |
|---|---|
| **La estética** | Low-poly, colores planos y vivos, sin texturas, sin filtros y sin un aspecto gris. También la luz y el cielo de cada día |
| **El menú y la interfaz** | La portada, la letra, los colores, los íconos y lo que se ve al jugar. Sin mapa en pantalla, barra de hambre ni flechas hacia la comida |
| **Lo que ya está modelado** | Cómo se ven los personajes, los edificios, los vehículos y los objetos |
| **La historia** | Los personajes, el orden de los días y los dos finales, como están en [HISTORIA.md](HISTORIA.md) |

Arreglar una falla sí se puede: una pared que parpadea o un texto cortado no son parte de la estética.

**Si crees que algo de esto debería cambiar,** proponlo en un *issue* de idea, con una imagen de cómo se vería. El autor lo revisa y decide. Un *pull request* que lo cambie sin ese acuerdo se cierra.

### Lo que agregues es parte de la historia

Todo lo nuevo tiene que pertenecer a la historia y enriquecerla. Un personaje, un accesorio o una nota entran si podrían estar en esa Bogotá, en esos días, y si le cuentan algo a quien juega. En [HISTORIA.md](HISTORIA.md#cómo-saber-si-algo-encaja) hay tres preguntas para saberlo, con ejemplos.

### No se admiten

| Qué | Por qué |
|---|---|
| Anuncios, pagos o cualquier forma de ganar dinero | La licencia no lo permite |
| Rastreadores, o más datos de quien juega | Solo se cuenta lo que dice [design/14-estadisticas.md](design/14-estadisticas.md) |
| Modelos, música o código sin licencia clara, o sacados de otros juegos o tiendas | No se pueden publicar |
| Logos y marcas reales | Aquí las marcas se parodian |
| Fotos de otras personas, o texturas calcadas de fotos o de Google | Son de sus autores |
| Contenido obsceno o sexual, odio, burlas a personas reales o violencia contra niños | No es ese tipo de juego |
| Lo que no tiene que ver con la historia: memes, publicidad o personajes de otras películas, series o juegos | Rompe el mundo del juego |
| Archivos `.blend`, o niveles y modelos cambiados sin el script que los hace | No se pueden revisar ni rehacer |
| Cambios masivos de formato, o hechos en serie sin probarlos | Revisarlos cuesta más de lo que aportan |

## Enviar un *pull request*

1. Haz una copia (*fork*) y una rama para un solo cambio.
2. Hazlo lo más pequeño posible. Dos arreglos distintos son dos *pull requests*.
3. Revisa las reglas y que compile:

   ```bash
   python3 prototype/tools/check_repo.py
   npm --prefix prototype run build
   ```

4. Juégalo en primera y en tercera persona.
5. Ábrelo y completa la plantilla, que aparece sola.

### Qué debe llevar

| Parte | Qué se escribe |
|---|---|
| **Qué se hizo** | Qué cambia y por qué, en dos o tres frases, y el *issue* donde se acordó |
| **Qué se agregó** | Cada cosa nueva: si es un modelo, un personaje, un accesorio, un objeto, un sonido o un texto, cómo se llama, dónde aparece, quién lo hizo y con qué licencia |
| **Cómo se ve** | Imágenes dentro del juego. Si algo cambió, antes y después desde el mismo punto. Si es un modelo, de frente, de lado y junto al papá, para ver el tamaño |
| **Qué aporta a la historia** | Por qué está ahí y qué cuenta. Si es un arreglo, no aplica |
| **Cómo se probó** | Día, zona, cámara, navegador y computador |
| **Qué no se probó** | Dilo siempre: no es motivo de rechazo |

Las imágenes se arrastran al texto del *pull request*; no se agregan al repositorio. Sin esta información no se revisa.

Los mensajes de los commits siguen [Conventional Commits](https://www.conventionalcommits.org/es/v1.0.0/), por ejemplo `fix: keep the infected out of the church`.

**Si usas inteligencia artificial,** está bien, pero respondes por lo que envías: debes entenderlo y haberlo probado. Dilo en el *pull request*.

## Cómo se revisa

- **Quién decide:** [@CarlosLeonCode](https://github.com/CarlosLeonCode), autor del juego. Tiene la última palabra sobre la historia, el aspecto y lo que entra.
- **Qué se mira:** que respete estas reglas, que encaje en la historia, que funcione en las dos cámaras, que no baje de 60 cuadros por segundo y que se entienda.
- **Cuánto tarda:** es un proyecto hecho en ratos libres, así que no hay un plazo. Si pasan dos semanas sin respuesta, deja un comentario.
- **Si no entra,** se explica por qué. Puedes usar tu versión en tu propia copia, dentro de la licencia.

## Reglas del proyecto

| Tema | Regla |
|---|---|
| **Idiomas** | Interfaz, narración y documentos en español neutro. Los diálogos, como se habla en Bogotá. Código y comentarios en inglés |
| **Cámaras** | Toda acción nueva funciona en primera y en tercera persona |
| **Aspecto** | El del juego, sin cambios. Lo nuevo es low-poly, de colores planos y con modelos propios |
| **Edificios** | Los reales de Bogotá. Las fotos solo se miran |
| **Sonidos** | Grabaciones reales, no hechas con código. CC0 de preferencia, o CC BY |
| **Material de otros** | Se anota en `CREDITS.md`, con autor, enlace y licencia, en el mismo cambio |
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

Los archivos de Blender (`.blend`) no están en el repositorio: cada uno se crea con su script. Por ejemplo, el taxi:

```bash
blender --background --factory-startup --python art/src/taxi.py
```

Calcular la luz de un nivel puede tardar bastante. Si tu cambio lo necesita y no puedes hacerlo, dilo en el *pull request*.

## Licencia de lo que aportas

Al enviar un cambio aceptas que se publique con las licencias del proyecto, que no permiten ganar dinero con él: PolyForm Noncommercial 1.0.0 para el código y CC BY-NC-SA 4.0 para lo demás. Sigues siendo autor de lo tuyo. Envía solo material propio, o de otros con una licencia que lo permita.
