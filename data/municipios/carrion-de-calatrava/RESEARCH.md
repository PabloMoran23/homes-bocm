# Carrión de Calatrava — fuentes y cobertura

Revisión y captura en acceso público de solo lectura el **2026-12-05 UTC**.

## Tablón municipal

- La web municipal enlaza el tablón oficial de la Diputación: [Tablón electrónico de Carrión de Calatrava](https://etablon.dipucr.es:4443/eTablon/tablon.jsf?entidad=009). Es una instancia dedicada al Ayuntamiento (entidad `009`), no el BOP provincial general.
- El tablero expone «Últimas publicaciones», siete listas por categoría («Contratación administrativa», «Notificación por edictos», «Convocatorias de Junta de Gobierno Local», «Oposiciones y Concursos», «Convocatoria de Pleno», «Presupuestos, Ordenanzas y Reglamentos» y «Convocatorias de sesiones») y «Ver Histórico». Se consultaron las listas de categoría además de «Últimas publicaciones» y el archivo histórico. No se aplicaron filtros por contenido o fecha.
- El archivo histórico tiene paginación RichFaces y se recorrieron las **67 páginas** expuestas: 66 páginas con diez filas y la última con cinco. La lista vigente inicial aportó seis filas. Se visitaron también las siete vistas por categoría; en la captura actual no añadieron avisos distintos. El lector conserva una detección de página siguiente y un límite de seguridad de 1.000 solicitudes; cualquier error, repetición o límite produce `truncated: true`.
- Resultado de la captura en `evidence/anuncios.jsonl`: **671 anuncios únicos**, sin truncamiento (`evidence/anuncios_state.json`, `complete: true`). Los 671 tienen título, descripción, origen, categoría original, identificador de documento y PDF adjunto. Las diez categorías originales presentes fueron: Empleo público (338), Otros/Varios (102), Planes de empleo (67), Convocatoria de Pleno (55), Presupuestos, Ordenanzas y Reglamentos (27), Notificación por edictos (23), Contratación administrativa (19), Padrones fiscales (15), Notarías y Registros de la Propiedad (15) y Convocatorias de sesiones (10).
- La tabla llama a sus fechas «Vigencia»; por ello se guardan como `fecha_inicio_vigencia` y `fecha_fin_vigencia`, no como fechas de publicación. En esta lectura las fechas de inicio abarcan **2019-09-17–2026-12-01** y las de fin **2019-09-20–2026-12-31**. Si la fuente no mostrara una fecha se mantendría vacía.
- Los PDF usan el repositorio oficial dedicado del tablón, por ejemplo [39068.pdf](https://sedescr.dipucr.es/contenido/general/etablon/repositorio/009/39068.pdf). Los IDs combinan la identidad de la sede con el identificador de archivo, estables entre lecturas.
- La [página municipal de sede electrónica](https://sedescr.dipucr.es/carrion-de-calatrava/) muestra una sección de novedades y un enlace «Acceder al Tablón de Edictos» que lleva a la misma instancia; sus novedades visibles enlazan al mismo repositorio documental. Se considera espejo de la fuente dedicada, no una lista adicional. La página municipal también enlaza perfiles separados de contratación del Estado; son servicios distintos, no parte del tablón municipal. El BOP general de Ciudad Real queda fuera de este alcance.

## Planeamiento

- La página oficial [Plan de Ordenación Municipal (POM)](https://www.carriondecalatrava.es/areas-y-servicios/urbanismo/plan-de-ordenacion-municipal) expone documentos del instrumento de planeamiento: memorias, normas, fichas, planos, catálogo y estudios. El adaptador captura el inventario como un proyecto documental sin inferir fechas ni geometrías.
- La lectura produjo un registro POM con **50 documentos oficiales**, guardado en `evidence/proyectos.jsonl`; no hay geometría vinculada ni información suficiente para marcarlo listo para publicación. Este inventario acredita una fuente municipal de planeamiento, no un registro de ejecución de obras.
- Licencias y calendario quedan desactivados: no se verificó un registro público fiable de licencias ni una fuente municipal de programación de obras. `geocode.jitter_missing` permanece `false`.

## Verificación

- Captura mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: `status: ok`, 671 filas, 74 acciones de formulario/paginación y `truncated: false`.
- Pruebas deterministas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_carrion_de_calatrava` — cinco pruebas correctas. Cubren un bando no urbanístico, metadatos/fechas, IDs estables, categorías, vistas de archivo y paginación con varias páginas.
