# Monterrubio de Armuña — INE 37202

Verificación y captura pública: **2026-12-06**. Lectura anónima, solo GET,
sin iniciar sesión ni enviar formularios.

## Tablones y archivos consultados

- [Tablón oficial Gestiona](https://monterrubiodearmuna.sedelectronica.es/board/)
  — HTTP 200. Se leyó la lista completa con el lector compartido Gestiona; una
  fila en la página inicial, 0 clics de paginación. Registro: «ANUNCIO JURADO»,
  expediente `302/2024`, procedimiento `Procedimiento Genérico`, categoría
  `Anuncios`, publicación `2024-12-20`, descripción sobre la lista definitiva
  de candidatos a tribunal del jurado. El documento enlazado desde la fila es
  su preview oficial.
- [Inicio de la sede](https://monterrubiodearmuna.sedelectronica.es/info.0)
  muestra un enlace «Archivo». Seguido con la sesión pública y cookies de
  lectura; la respuesta es «Identificación electrónica» / «es necesario
  identificarse». No se intentó eludir el acceso. El archivo Gestiona queda como
  **cobertura parcial** y el estado de captura se marca incompleto.
- [Archivo municipal de noticias y avisos](https://monterrubiodearmuna.es/noticias-avisos/)
  se describe como noticias, avisos y anuncios del Ayuntamiento y la Secretaría.
  La [API pública de publicaciones](https://monterrubiodearmuna.es/wp-json/wp/v2/posts?per_page=100&page=1&_embed=wp%3Aterm)
  respondió HTTP 200, con `X-WP-Total: 73` y `X-WP-TotalPages: 1`. Se capturaron
  los **73 posts** completos, sin filtrar por categoría o fecha, incluyendo sus
  categorías, fecha publicada, cuerpo de texto y enlaces a adjuntos encontrados.
  Hay **46 enlaces de adjuntos en 34 posts**. La fecha publicada cubre
  `2026-06-17` a `2026-11-14`; los 73 posts tienen fecha explícita. Los IDs son
  los IDs estables de WordPress con prefijo municipal. Se conservaron también
  publicaciones de actividades y educación, pues el archivo no se filtró por
  tema.
- [Anuncios del municipio en la Diputación de Salamanca](https://www.lasalina.es/Aplicaciones/GestorInter.jsp?codmun=202&funcion=lstAnuncios&prestacion=anunciosayuntamientos)
  — HTTP 200; la página específica del municipio declara «No se dispone de
  anuncios para este municipio». Se consideró una lista vacía confirmada, no un
  error. El [BOP provincial general](https://www.lasalina.es/lasalina/organizacionyrrhh/serviciosgenerales/boletin/bop.html)
  es un feed provincial ajeno al tablón municipal y no se captura. La sede
  también enlaza el perfil de contratante; no se incorporó el servicio de
  contratación independiente.

## Resultado de captura

El manifest dirige `anuncios_runner.update` a `evidence/`. La ejecución produjo
**74 registros únicos**: 1 del tablón Gestiona y 73 del archivo municipal de
publicaciones. Se visitaron el tablón principal, la página de entrada de la
sede, el destino del enlace Archivo, la página 1 de la API WordPress y la página
de anuncios del municipio de la Diputación. No fue necesaria paginación en vivo
en Gestiona ni en la API (la prueba unitaria fuerza dos páginas). La unión quedó
marcada `complete: false` por el archivo de la sede que requiere identificación;
no se sustituyó ese vacío de acceso con suposiciones. Las fechas/expedientes y
categorías se conservan cuando están expresamente disponibles en cada fuente.

Evidencia local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
Cada anuncio queda pendiente de clasificación por el pipeline compartido.

## Planeamiento y licencias

La [página municipal de Urbanismo](https://monterrubiodearmuna.es/urbanismo/)
publica cinco encabezados de normas y modificaciones urbanísticas, pero el HTML
público observado no aporta enlaces directos de documento ni fechas asociadas a
esas entradas (las tarjetas son elementos sin destino de enlace). No se verificó
un feed de expedientes de planeamiento que permita capturar registros con origen
y fecha fiables. Por eso `proyectos.enabled: false`; la página es útil como
referencia, pero no se presenta como inventario completo. Licencias y agenda se
mantienen desactivadas; no se ha verificado un registro público de licencias.
No se generan coordenadas.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_monterrubio_de_armuna`
— 3 pruebas correctas: captura de anuncio de empleo no urbanístico con categoría
original y adjunto; recorrido/deduplicación de archivo paginado; unión de fuentes
Gestiona y municipal. La captura real con `municipio.anuncios_runner.update`
devolvió `status: ok`, 74 filas y `truncated: true` por el archivo autenticado.
