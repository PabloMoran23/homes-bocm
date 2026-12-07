# Trabada: fuentes municipales

## Tablón oficial de anuncios

- Portal municipal: [Concello de Trabada](https://trabada.gal/). Su navegación enlaza con la [sede electrónica oficial](https://trabada.sedelectronica.gal/).
- Listado oficial completo expuesto: [Taboleiro de anuncios](https://trabada.sedelectronica.gal/board). La portada de la sede ([Inicio](https://trabada.sedelectronica.gal/info.0)) muestra una selección reciente y enlaza al mismo tablón.
- La sede se identifica como esPublico Gestiona; el HTML del tablón conserva las columnas Documento, Expediente, Procedemento, Categoría, Descrición y Data de Publicación, y usa paginación Wicket «Máis». El manifest fija la URL `.gal` porque la detección automática del lector Gestiona solo reconoce hosts `.sedelectronica.es`.
- Lectura en vivo: 10 avisos, dos respuestas/páginas visitadas (HTML inicial y una respuesta AJAX), un clic de paginación, `truncated=false` y `complete=true`. La respuesta oficial final oculta el botón «Máis», que confirma el final del listado expuesto. Se capturaron 10 IDs únicos estables asociados a UUID de documento. No se aplicaron filtros.
- Los 10 registros incluyen URL pública `preview-document` y expediente; los 10 contienen fecha de publicación. Fechas observadas: 2024-12-27 a 2026-12-03. Categorías originales: Anuncios (9), Emprego Público (1). Procedimientos originales: Xenérico por Concorrencia Competitiva (4), Seleccións de Persoal e Provisións de Postos (3), Procedemento Xenérico (2), Subvencións Solicitadas a Outra Administración (1). La descripción se conserva cuando figura en la tabla. No se observó fecha fin.
- La opción «Arquivo» de la sede se verificó: conduce a [Catálogo de trámites](https://trabada.sedelectronica.gal/dossier.1), con un trámite de consulta de fondos de archivo, no a un archivo histórico público de anuncios. No se encontró una segunda lista o archivo municipal de publicaciones en el portal del Concello. Por tanto, el resultado completo se refiere a todos los registros que el tablón público expone en esta lectura; la sede no ofrece en estas páginas una consulta pública del histórico de avisos retirados.
- La web municipal tiene noticias y un enlace de perfil del contratante. Son fuentes informativas/servicios distintos, no réplicas identificadas del tablón oficial. El [BOP de Lugo](https://deputacionlugo.gal/) es un boletín provincial general y la plataforma de contratación tampoco es un tablón municipal; no se mezclan esos feeds en esta captura. Se han visto publicaciones de Trabada en el BOP y documentos municipales alojados en la Diputación, pero no un archivo dedicado de tablón municipal allí.

## Planeamiento / salida normal de proyectos

- Fuente oficial contrastada: [inventario urbanístico SIOTUGA de la Xunta de Galicia](https://siotuga.xunta.gal/siotuga/urb?lang=es_ES), fila INE 27061. Publica el Plan Básico Municipal, fecha de aprobación 2022-08-05 y estado «Planeamiento general adaptado a la LSG».
- Documento oficial de aprobación: [DOG, Orde do 5 de agosto de 2022](https://siotuga.xunta.gal/siotuga/documentos/urbanismo/TRABADA/documents/28451no001.pdf). El DOG acredita su publicación el 2022-08-22. Se guardan esas fechas por separado; no se infieren fechas de actuaciones adicionales ni geometría.
- El adaptador publica el inventario verificado como proyecto con `publication_ready=false`, sin coordenadas ni geometría. No se identificó un catálogo municipal público de licencias concedidas; `licencias.enabled=false`.

## Evidencia local y verificación

La captura ejecutada con `municipio.anuncios_runner.update` guardó `anuncios.jsonl` y `anuncios_state.json` bajo `evidence/`, y se preservaron las respuestas consultadas: `trabada-board.html`, `trabada-board-page-1.html`, `trabada-board-page-2.xml`, `trabada-home.html` y `trabada-siotuga.html`. `evidence/proyectos.jsonl` contiene la salida verificada del feed de planeamiento.

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_trabada` pasa (2 pruebas): registro SIOTUGA y conservación de un aviso de empleo no urbanístico junto con paginación de más de una página.
