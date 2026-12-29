# Estadísticas anónimas

Decidido por el autor el 29 de diciembre de 2026: medir cuántas personas entran, cuántas juegan, desde dónde, a qué horas y cuánto tiempo, con **PostHog**. El juego no tiene servidor propio, así que envía avisos cortos a ese servicio.

**Sin clave no se envía nada.** Así queda cualquier copia que alguien descargue del repositorio.

## Antes de publicar

1. En PostHog, entrar a la configuración del proyecto y activar **Discard client IP data**. El país y la ciudad se siguen viendo, pero la dirección IP no se guarda.
2. En el mismo lugar, poner la zona horaria en **America/Bogota**.
3. En Netlify, agregar las dos variables de la clave, como dice [13-publicacion.md](13-publicacion.md).

## Dónde está la clave

El asistente de PostHog la dejó en `prototype/.env`, que no está en git:

| Dato | Qué es |
|---|---|
| `VITE_POSTHOG_PROJECT_TOKEN` | El *Project token*, que empieza por `phc_`. Es público: sirve para enviar, no para leer |
| `VITE_POSTHOG_HOST` | La dirección que recibe los avisos |

- **La *Personal API key*, que empieza por `phx_`, nunca va en el juego.** Esa sí permite leer los datos.
- Para construir en otro computador, se copia `prototype/.env.example` como `.env` y se completa. Netlify construye el sitio sin ese archivo: los dos datos van en sus variables de entorno.
- En `SITES`, en [stats.key.ts](../prototype/src/stats.key.ts), se puede escribir la dirección del juego, sin `https://`, para que no cuenten las copias publicadas en otro sitio.

## Qué se envía

| Aviso | Cuándo | Qué lleva |
|---|---|---|
| `$pageview` | Al abrir la página de presentación (`/`) o el juego (`/game`) | La dirección abierta y la página de la que viene |
| `juego_cargado` | Cuando la portada está lista | `partida` (nueva o guardada) y `segundos` de espera |
| `carga_fallida` | Si el juego no abre | `motivo`: `sin_3d` (el navegador no muestra gráficos 3D) o `descarga` (no llegó un archivo) |
| `partida empezada` | Al entrar por primera vez en esa visita | `partida`, `dia` y `hora`, la del computador de quien juega |
| `minutos jugados` | Cada 5 minutos de juego, y al irse con lo que falte | `minutos` y `dia`. Las pausas no cuentan |
| `dia alcanzado` | Al pasar a otro día | `dia` |
| `final elegido` | Al dar la dosis | `final` (`lucia` o `rincon`) |
| `prologo_saltado` | Al saltar el Día 0 | |
| `partida_reiniciada` | Al borrar la partida para empezar otra | `dia` |
| `jugador_murio` | A la tercera herida | `dia` y `zona` |
| `viaje_realizado` | Al llegar a otra zona | `zona` y `dia` |
| `vehiculo_usado` | Al subirse | `tipo` y `dia` |
| `comida_repartida` | En la mesa | `platos`, `agua` y `dia` |
| `encargo_completado` | Al cumplirlo | `encargo` y `dia` |
| `hogar_cambiado` | Cuando la familia se muda | `hogar`, `echados` y `dia` |
| `$exception` | Si algo falla en el código | El error |

- **Quién es quién:** un número al azar, guardado en el navegador, distingue a cada jugador. No hay nombre, correo ni cookies.
- **Lo que PostHog agrega a cada aviso:** navegador, sistema, idioma, tamaño de pantalla y zona horaria. El país y la ciudad los calcula a partir de la conexión; la ciudad es aproximada.
- **Lo que está apagado:** registrar clics, grabar la pantalla, mapas de calor y encuestas. Se apaga en `ONLY`, en `posthog.ts`, y vale aunque el sitio de PostHog lo tenga activado.
- **Se cuenta a todos** (decidido por el autor el 29 de diciembre de 2026): no hay interruptor en el juego ni en la página de presentación. Lo que se cuenta está explicado en los [términos y condiciones](../prototype/terminos.html), en `/terminos`, con enlace desde el pie de la página y la portada del juego.
- **No cuentan** el juego en desarrollo ni el modo de prueba.

## Cómo leerlo

Cada pregunta es un gráfico de tipo *Trends*:

| Pregunta | Cómo se arma |
|---|---|
| ¿Cuántos entran? | `$pageview`, usuarios únicos |
| ¿Cuántos pasan de la presentación al juego? | Un gráfico de tipo *Funnel*: `$pageview` con *Path name* `/` y después `juego_cargado` |
| ¿Cuántos juegan? | `partida empezada`, usuarios únicos |
| ¿Desde dónde? | `partida empezada`, separado por país o ciudad |
| ¿A qué horas? | `partida empezada`, separado por `hora` |
| ¿Cuánto tiempo, en promedio? | Una fórmula `A / B`: A es la suma de `minutos` en `minutos jugados`; B, los usuarios únicos de `partida empezada` |
| ¿Hasta dónde llegan? | `dia alcanzado`, usuarios únicos, separado por `dia` |
| ¿Qué final eligen? | `final elegido`, separado por `final` |
| ¿A cuántos no les abre? | `carga_fallida`, usuarios únicos, separado por `motivo` |
| ¿Dónde mueren? | `jugador_murio`, separado por `zona` |
| ¿Desde qué red llegan? | `$pageview`, separado por *Referring domain* |

## Lo que hay que saber

- **Los números quedan por debajo de la realidad:** algunos bloqueadores de publicidad frenan estos avisos.
- **La misma persona cuenta dos veces** si juega en dos navegadores o borra sus datos.
- El plan gratis llega a un millón de avisos al mes y guarda los datos un año ([precios](https://posthog.com/pricing), revisado el 29 de diciembre de 2026). Una partida entera usa unos 100, según una estimación.
- **Los nombres de los avisos no se cambian:** los gráficos de PostHog los buscan tal como están escritos.

El código está en `prototype/src/stats.ts`, que decide qué se avisa, y en `posthog.ts`, que lo envía. **`posthog.ts` se pide aparte y nada lo espera:** hay navegadores que lo bloquean, y el juego tiene que abrir igual. Si se agrega un dato, se agrega también aquí y en `prototype/terminos.html`, y ahí se cambia la fecha.
