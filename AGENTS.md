# Toque de queda: contexto para quien trabaje en el proyecto

El juego se llama **Toque de queda** (decidido el 28 de diciembre de 2026). La carpeta y las claves de guardado siguen diciendo `zompol`, que era el nombre provisional.

Juego de zombies para navegador ambientado en Bogotá. Mundo semiabierto, con historia, saqueo y sigilo. Es un proyecto corto, hecho por una persona con ayuda de Claude: la historia dura de 2 a 3 horas como máximo. Más adelante seguiría en otras ciudades de Colombia.

**Estado en una línea:** el juego está completo y se puede jugar entero; falta probarlo de corrido, corregir lo que aparezca y publicarlo.

Última actualización: 28 de diciembre de 2026. Lo marcado con **[P]** es propuesta sin aprobar, igual que en `design/`.

## La historia en corto

Base aprobada el 28 de diciembre de 2026: `design/01-historia.md`. Los detalles marcados con **[P]** en ese archivo siguen abiertos.

Un padre intenta proteger a su familia, que son su esposa, su hija Lucía y su perro, en una Bogotá infectada. Meten al perro herido en la casa y ese descuido termina contagiando a Lucía. Tres etapas:

1. **La torre:** La Candelaria, El Centro y el cementerio. Buscar comida y sedantes, y esconder lo que le pasa a Lucía.
2. **Hayuelos:** un refugio con abundancia y una regla, cero infectados. El doctor Rincón habla de una única dosis y del último vuelo.
3. **El tramo final:** el instituto, por la dosis, y el aeropuerto, donde se decide a quién se le da. Cierra con un "continuará" en otra ciudad.

## Decisiones firmes

**Aspecto**
- Low-poly limpio, colores planos y vivos, sin texturas ni filtros. Modelos propios hechos en Blender. Synty POLYGON es solo referencia de estilo: no se copia ni se importa.
- Día 0 soleado. Desde la invasión, nublado y oscuro, con poca luz que parpadea lento, pero nunca gris.
- **Los edificios son los reales de Bogotá, hechos a partir de fotos, no inventados.** Se compara cada uno con su foto desde el mismo punto antes de pasarlo al juego. Las fotos de Google solo se miran: no se calcan, no son texturas y no se guardan en el proyecto.
- Lo que hace que una calle parezca Bogotá: andén de losas pequeñas, vías gastadas, ladrillo oscuro y desparejo, cables, avisos, puestos con sombrilla y los cerros al oriente.
- **Estilo más detallado, en prueba (28 de diciembre de 2026):** la plaza de La Candelaria se rehízo según una imagen del autor: sol cálido y bajo, nubes, charcos que reflejan, adoquines gruesos, buganvilias, materas, bandera y tablero. Sigue siendo low-poly y sin texturas. El resto del mapa no cambia hasta que el autor apruebe la plaza.
- **Fuera del mapa no se ve vacío:** alrededor de cada zona la ciudad continúa, con tejados cerca, manzanas más atrás, y torres y cerros al fondo. Ya está en La Candelaria; falta revisar las otras zonas. Monserrate no se mueve.
- Alturas reales frente al papá. Lo que se comprime es la distancia entre lugares.
- Marcas parodiadas, sin copiar logos: Dayana, Lotter, Diadema, Sello Flojo, Yumbo.
- Las casas de La Candelaria y los apartamentos 501, 502 y 503 ya están aprobados.

**Juego**
- Empieza siempre en tercera persona; **V** cambia a primera. Toda acción nueva se hace para las dos.
- Se entra a todo edificio con puerta a la vista, y adentro hay algo que encontrar.
- Lo saqueado no vuelve a aparecer. Lo grande ocupa dos espacios. Se empieza con un canguro y se encuentran los morrales.
- El hambre debilita, pero nadie muere solo por hambre.
- Un infectado agarra, hay forcejeo y queda una herida. A la tercera sin curar, se muere.
- Al ganar una pelea se elige: derribar es temporal, rematar es para siempre.
- Las armas se gastan y se reparan con cinta. Pocas recetas, unas seis. Las prendas dan ventajas pequeñas.
- Elementos muy colombianos: sartén, chancla, ruana, sombrero vueltiao, changua, bandeja paisa, radio y baile según el género.
- Cada vehículo suena según su motor. Los buses se manejan.

**Mapa**
- Zonas: La Candelaria, El Centro, el cementerio, Hayuelos, el instituto y el aeropuerto. El aeropuerto se juega al final (decidido el 28 de diciembre de 2026) y se construye después de las otras.
- **Fuera del juego:** la Calle 26 como lugar, Paloquemao y la universidad. Sus fuentes están en `archivo/`, que solo tiene el autor.
- Se viaja con **E** en la salida de cada zona o con **M**, eligiendo en el mapa de la ciudad.
- **El mapa se abre con la historia** (decidido el 28 de diciembre de 2026): La Candelaria desde el Día 23, el cementerio el 24, El Centro el 25, Hayuelos el 26, el aeropuerto al oír la radio del Día 30 y el instituto el 31. Lo abierto no se vuelve a cerrar. La tabla es `OPENS`, en `citymap.ts`.

**Orden de trabajo** (cambió el 28 de diciembre de 2026: el autor siente los mapas solos y sin nada que hacer)
1. **Modo historia, por días**, según `design/11-modo-historia.md`: primero el Día 23 completo (buscar comida, repartirla, llevarle el plato a Lucía, dormir). Sin cocinar todavía.
2. **Vida en cada zona**, al mismo tiempo: animales, viento, sobrevivientes y un encargo por zona. Son piezas aparte; no se tocan los niveles ya calculados.
3. Después, los días 24 (enterrar al perro), 25 (sedantes) y 26 (irse), aprobados en ese orden, y los ajustes que el autor pida al recorrer las zonas.
4. El Día 0 ya se juega (`story/prologue.ts`); lo que tiene está en `design/07-dia-0.md`. La interfaz ya está hecha según dos imágenes del autor: código en `prototype/src/interface/` (`goals.ts` dice a dónde apunta la brújula cada día; comida, sedantes, llave y gasolina nunca se marcan). El hambre no lleva barra. La portada se compone en Blender con nuestros modelos (`art/src/portada.py`). Jugando, la pantalla va limpia: salud, aire, ruido y teclas aparecen cuando hacen falta y se van solas (`status.ts`). No hay mapa en pantalla, por decisión del autor. El estilo es de videojuego, no de página web: letra propia en mayúsculas (`art/src/letra.py` la dibuja y la exporta), tablas rojas inclinadas, nada de cajas redondeadas. «Bogotá · La Novena» va solo en el mapa de la ciudad. Pantalla completa con **L** o en Opciones (`interface/whole.ts`).

## Cómo correrlo

```bash
npm --prefix prototype run dev
```

- Página de presentación: http://localhost:5173/ (`prototype/index.html` y `prototype/src/landing/`; sus imágenes y el tráiler liviano, en `prototype/public/landing/`). No cuenta los finales ni menciona Monserrate, que es un mapa oculto. **No usa la portada del juego:** con la misma imagen, el autor la confundió con el menú. En teléfonos ofrece enviar el enlace, porque ahí el juego no funciona
- Juego: http://localhost:5173/game (`prototype/game.html`)
- Mapa de prueba, con todos los modelos: http://localhost:5173/muestra.html
- Modo de prueba, para saltar a cualquier día o zona: http://localhost:5173/game?dev (ver `GUIA-DE-PRUEBAS.md`; el código está en `prototype/src/dev.ts` y no sale en la versión publicada). Con **G** se vuela sobre el mapa con una cámara libre (`freecam.ts`)
- Comprobar tipos: `npm --prefix prototype run check`
- Comprobar las reglas del repositorio: `python3 prototype/tools/check_repo.py`. También corre en cada *pull request*
- Versión para publicar: `npm --prefix prototype run build`, que la deja en `prototype/dist`. Pesa unos 101 MB, 15 de ellos del tráiler: `vite.config.ts` quita el mapa de prueba y comprime niveles y modelos, y `src/files.ts` los abre. Todo archivo pesado se pide con `ask`, `where` y `Loader` de `files.ts`, no con `fetch` ni `GLTFLoader` directos

Guardar un archivo en `prototype/src` recarga las páginas abiertas, también las de las pruebas.

## Cómo está organizado

| Carpeta | Qué hay |
|---|---|
| `design/` | Diseño por temas, del 01 al 14. Es la fuente de las decisiones; se actualiza el mismo día |
| `art/src/` | Scripts de Blender que construyen los modelos |
| `art/models/` | Modelos exportados (`.glb`) |
| `prototype/src/` | El juego: TypeScript estricto y three.js, con Vite |
| `prototype/tools/` | Construcción de niveles (`build_*.py`, `zone.py`), luz horneada (`bake.py`) y sonidos (`sonidos.py`) |
| `prototype/public/level/` | Niveles generados: `.json`, `.bin` y `.walk.bin`. No se editan a mano |
| `archivo/` | Zonas retiradas y copia del trabajo en curso. No está en git: solo en el computador del autor |
| `HISTORIA.md` | Cómo es la historia y qué encaja en ella, para quien quiera aportar. Cuenta los finales |
| `README.md` y `CONTRIBUTING.md` | Presentación del proyecto; qué cambios se admiten y cómo se envían |
| `.github/` | Plantillas de *issues* y *pull requests*, y la revisión automática |
| `CREDITS.md` | Autor, enlace y licencia de todo lo ajeno |
| `LICENCIA.md` y `licencias/` | Qué licencia cubre cada parte, y los textos oficiales |

Archivos por donde empezar en `prototype/src`: `levels.ts` (zonas y salidas), `game.ts`, `stage.ts`, `loot.ts` e `items.ts` (objetos), `vehicles.ts` y `ride.ts`, `horde.ts` y `haunts.ts` (infectados), `citymap.ts`, `sound.ts` y `motor.ts`. Acertijos: `riddles/`. Monserrate: `peak/`. Interfaz: `interface/`. Modo historia: `story/script.ts` (textos y tabla de los días), `folk/lines.ts` (lo que dice la gente) y `life/places.ts` (lo que se mueve en cada zona).

La zona de Hayuelos se llama `ayuelos` en el código. En todo texto visible se escribe **Hayuelos**.

## Reglas técnicas

- Meta: 60 cuadros por segundo. Cada `.bin` de zona, por debajo de 16 MB.
- Blender 5.1, sin ventana. No correr muchos renders a la vez: el equipo tiene 16 GB de memoria y poco disco libre.
- Una marca del nivel con el id de un vehículo (`ayuelos_bus_rojo`) o `valla_1`, `valla_2` manda sobre los números del código. La buseta aparece cuando Hayuelos tenga la marca `buseta`.
- Las partidas viejas no hace falta conservarlas.
- La calle y las casas de La Candelaria salen de las mismas piezas: quien cambie `homes.py`, `casa_candelaria.py` o un modelo `casa_*_abierta` tiene que correr **`build_houses.py` y `build_street.py`**. Con uno solo, las paredes quedan repetidas y parpadean.
- El juego dibuja cada cara de un solo lado y Blender de los dos: una cara al revés se ve bien en Blender y es un hueco en el juego. Dos caras de distinto color en el mismo plano parpadean; `planes.py` las separa al construir. Entre piezas distintas las separa `prototype/tools/clashes.py`, que se corre después de construir `houses`, `street` o `tower`.
- En la plaza, el piso sale de `art/src/empedrado.py`, y las plantas, los objetos y la ciudad de fondo, de `art/src/plaza.py`. `street.bin` ya pesa 14,5 de 16 MB. Los charcos están en `prototype/src/puddles.ts` y `levels.ts`: el piso se hunde donde ellos van, así que se mueven los dos juntos.
- Para una copia del juego con otro servidor, usar un `cacheDir` propio de Vite: con `node_modules` enlazado se reescribe el caché del juego en uso.
- Antes de reemplazar algo que funciona, guardar una copia. Después, revisar tipos, recorrerlo con teclado en las dos cámaras y mirar las imágenes.

## Sonido y licencias

- Grabaciones reales, no sonidos hechos con código. Preferir CC0. Se anotan en `CREDITS.md` el día que entran.
- **Pedir permiso antes de descargar**, con nombre, fuente y tamaño. Cada permiso vale solo para esos archivos.
- El código es público y nadie puede ganar dinero con él, así que no se llama "open source". Licencias, aprobadas el 28 de diciembre de 2026: PolyForm Noncommercial 1.0.0 para el código y CC BY-NC-SA 4.0 para arte, historia y sonido propios. El resumen está en `LICENCIA.md` y los textos oficiales, en `licencias/`, que no se editan.

## Cómo trabajar con el autor

- Respuestas cortas, en español, con una sola pregunta a la vez.
- Mostrar avances jugables pronto: cada parte entra apenas funciona y los detalles se pulen después.
- Decir con claridad qué está en el juego, qué es provisional y qué no se probó.
- Interfaz, narración y documentos en español neutro; los diálogos, como se habla en Bogotá. Código y comentarios en inglés.
- Es un repositorio git, abierto a quien quiera colaborar. Commits convencionales, sin atribución a IA, y solo cuando el autor los pida. Nada se sube sin su permiso. Qué cambios de otras personas se admiten está en `CONTRIBUTING.md`, aprobado el 28 de diciembre de 2026. No se agregan al repositorio fotos de otras personas, archivos `.blend` ni `archivo/`.

## Estado

**En el juego:** la torre con los tres apartamentos, La Candelaria con 23 casas abiertas, Hayuelos hecho con fotos, con el refugio dentro del centro comercial (inspección, dormitorios, comedor, enfermería y radio), el Yumbo, el CAI, la ferretería y un apartamento que se abren, el instituto por dentro y por fuera, el aeropuerto desde la rampa hasta el último avión, El Centro en dos partes (la Séptima con Jiménez, con la iglesia; y San Victorino con la Décima y la Carrera 9, a donde se pasa a pie por dentro de un bus rojo), el cementerio en su orden real (portada, galería, avenida y capilla, con cuartos por dentro), saqueo y morral, linterna, infectados, heridas, golpes, armas de fuego, motos, carros y buses con el sonido de su motor, mapa de la ciudad.

**Modo historia (28 de diciembre de 2026):** el Día 23 completo: despertar, buscar comida, repartir los platos, llevarle el suyo a Lucía y dormir. El Día 24 completo: cargar al perro, la pala del jardinero y el entierro en el cementerio. El hambre se nota: corre menos y le cuesta recuperar el aire (`story/strain.ts`). En el refugio de Hayuelos hay nueve personas, con el doctor Rincón, y tres encargos. La madre vive en el 502. Hay palomas que delatan al papá, gente en la iglesia de El Centro, y en cada zona algo que se mueve y un encargo corto (`life/errands.ts`, `folk/errands.ts`); La Candelaria tiene al perro de la cuadra (`life/stray.ts`): si se le da comida, sigue al papá y gruñe cuando hay un infectado cerca. No es el perro de la familia. El juego tiene **dos finales** (decidido). Los refugios se marcan con `shelters` en `haunts.ts`: ahí no entran infectados.

**Usar los objetos (28 de diciembre de 2026):** **H** venda, **F** prende una vela o un fósforo si no hay linterna, y desde el morral se come, se bebe, se cura con alcohol y se lanzan botellas y latas para distraer. Para qué sirve cada cosa está en `prototype/src/purposes.ts`, y lo que hace, en `uses.ts`.

**Acertijos de la torre (28 de diciembre de 2026):** cuatro en cadena, uno por piso, hasta la tarjeta del teleférico, según `design/12-acertijos.md`. Código en `prototype/src/riddles/`. El ascensor anda entre el 5 y el 1 cuando se ponen los fusibles. La tarjeta abre Monserrate.

**Monserrate, el mapa oculto (28 de diciembre de 2026):** aparece en el mapa de la ciudad solo con la tarjeta. Se sube en la cabina y arriba están la vista con las tres luces, la foto de la familia, que calma a Lucía una noche, y la campana, que se toca una vez y vacía La Candelaria y El Centro hasta dormir. Código en `prototype/src/peak/`; el lugar, en `art/src/monserrate_arriba.py` y `prototype/tools/build_monserrate.py` (después de construir se corre `clashes.py`). **El santuario todavía no se comparó con fotos reales.**

**Radio y sonidos nuevos:** con pilas, la radio o un casete quedan sonando un minuto y atraen infectados (`radio.ts`). El latido se oye cuando alguien persigue al papá o le queda una sola herida (`pulse.ts`). `python3 prototype/tools/sonidos.py nuevos` rehace solo las grabaciones de esa tanda; sin `nuevos` las rehace todas.

**Lo que falta (28 de diciembre de 2026)**
- **Jugarlo de corrido.** La historia se juega entera, del Día 0 al 32 y con los dos finales, pero nadie la hizo de principio a fin. El autor quiere cerrar el proyecto: se corrige lo que encuentre y no se agrega nada sin que lo pida.
- **Comparar Monserrate con fotos reales.** La ciudad que se ve desde arriba ya tiene calles, manzanas y torres; su trazado es inventado.
- **Estadísticas anónimas:** con PostHog (`stats.ts`). La clave está en `prototype/.env`, fuera de git; sin ella no se envía nada. Solo se manda lo que dice `design/14-estadisticas.md`: si se agrega un aviso, se agrega ahí y en los términos (`prototype/terminos.html`). Se cuenta a todos, sin interruptor, por decisión del autor. Falta ver llegar los datos desde el sitio publicado.
- **Publicar:** en Netlify, que construye desde GitHub según `netlify.toml`. **Publicado el 29 de diciembre de 2026** en https://toque-de-queda.netlify.app. Cada cambio en `main` lo vuelve a construir y gasta créditos, así que conviene juntar las correcciones. El autor firma como CarlosLeonCode, sin correo ni enlaces. Todo está en `design/13-publicacion.md`.
- **Fuera del alcance por ahora:** cocinar, bailar y los acertijos de los otros cinco mapas, que son propuesta **[P]** en `design/12-acertijos.md`.
- Dónde está cada etapa: Día 0 en `story/prologue.ts`; el refugio y el secreto en `refuge.ts`; el instituto en `institute.ts`; el aeropuerto y la oleada en `family.ts` y `flight.ts`; los finales en `ending.ts`.
- El archivo de Hayuelos casi llega al límite (15,74 de 16 MB).

**Quién trabaja en qué (28 de diciembre de 2026):** La Candelaria (calle, casas, torre y apartamentos) la cambia Antigravity; ese mismo día, a pedido del autor, Claude Code corrigió ahí las fallas de los modelos y volvió a calcular la luz. Conviene partir de los archivos actuales, no de copias anteriores. Claude Code trabaja en Hayuelos, El Centro, el cementerio, el instituto y los vehículos. Nadie toca los archivos del otro; en los compartidos (`levels.ts`, `loot.ts`, `zone.py`, `bake.py`) cada uno cambia solo las líneas de su zona.

**Fallas conocidas**
- El juego no suelta de la memoria las zonas visitadas: después de recorrerlas todas ocupa unos 1,3 GB. No crece más, pero puede pesar en equipos modestos.
- En primera persona, las armas de dos manos muestran una sola.
- Reparar con cinta usa el gesto de vendarse.
- No hay marcas de bala ni clic de arma vacía. La cauchera se recoge, pero no hace nada.

El trabajo en curso se hizo en una carpeta temporal del sistema, que se puede borrar al reiniciar. El autor guarda una copia de sus fuentes, fichas de fotos y guía de zonas en `archivo/en-curso/`.
