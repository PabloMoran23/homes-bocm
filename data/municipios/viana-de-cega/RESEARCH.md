# Viana de Cega (47193)

## Fuentes de anuncios revisadas

- Tablón oficial de la Sede Electrónica municipal (Gestiona): <https://vianadecega.sedelectronica.es/board/>. Configurado en `anuncios.board_url` y leído por `municipio.gestiona_board.read_board` a través de `municipio.anuncios_runner.update`.
- Portada/catálogo oficial de la sede: <https://vianadecega.sedelectronica.es/>. Enlaza el tablón y muestra una selección de avisos recientes. El endpoint de tablón consultado expone la tabla de documentos con campos de título, expediente, procedimiento, categoría, descripción y fecha de publicación.
- Web municipal: <https://vianadecega.es/>. Revisada para buscar otras listas de anuncios o un archivo dedicado; las páginas públicas localizadas son páginas temáticas/documentales, no una réplica del tablón general.
- “Viana de Cega Informa” en Bandomovil: <https://www.bandomovil.com/vianadecega>. Es un canal municipal de comunicación con publicaciones informativas y archivo paginado (incluye avisos de servicio y noticias). Sus entradas enlazan al tablón Gestiona como fuente oficial de bases y anuncios. No es una réplica dedicada del tablón o de una gaceta municipal, por lo que queda como enlace útil y no se suma a la captura legal de anuncios. El BOP de Valladolid general y el perfil/servicio de contratación independiente tampoco se incorporan como fuentes municipales de anuncios.

Páginas consultadas durante la revisión: `/board/` (listado completo Gestiona, 1 página en la captura), portada de sede `/`, catálogo `/info.0` (visto en el índice público de sede), portada municipal `/`, página Bandomovil del municipio (página 1 y enlaces visibles al archivo paginado), y portada del archivo PLAU de Castilla y León. Las rutas dinámicas de sede pueden redirigir en clientes sin sesión, pero el endpoint público `/board/` respondió directamente con HTTP 200.

No se encontró en la sede una opción separada de archivo histórico del tablón. El endpoint `/board/` devolvió una tabla pública con 7 filas de avisos y no contenía control “Mostrar más”, enlace de archivo ni botón de paginación. Esto acredita la captura completa de la lista que ofrece actualmente ese endpoint, no un histórico de anuncios ya retirados.

## Captura local

Ejecución solicitada: `municipio.anuncios_runner.update` con `manifest._output_dir = evidence/`, el 2026-12-06. Resultado: `status=ok`, `rows=7`, `clicks=0`, `truncated=false`; `anuncios_state.json` marca `complete=true`. Se preservó la respuesta de la página en `evidence/board-page-1.html`, y la salida normalizada está en `evidence/anuncios.jsonl`.

Se conservaron para los 7 registros el título, URL pública de preview del documento, expediente, procedimiento y categoría originales. Los 7 tenían fecha de publicación explícita; el rango capturado es 2025-01-01 a 2026-12-04. Ninguno exponía fecha de fin. Las categorías de origen fueron “Anuncios” (6) y “Empleo Público” (1). Los expedientes y procedimientos se mantienen en cada registro. Las fechas fueron normalizadas a ISO `YYYY-MM-DD`; no se infirieron fechas faltantes.

La tabla incluye anuncios de temas distintos, como “ELECTORES VIANA DE CEGA” y empleo municipal, además de publicaciones tributarias. No se aplicaron filtros por materia, categoría ni fecha. Sus filas entran con `clase: pendiente` para clasificación posterior.

## Urbanismo y otras salidas

El portal de la Junta dispone del Archivo de Planeamiento Urbanístico y Ordenación del Territorio (PLAU): <https://servicios.jcyl.es/PlanPublica/default_plau.do>. Es un archivo documental de instrumentos vigentes, no un feed municipal de expedientes/propuestas en curso. No se verificó un inventario municipal fiable de proyectos urbanísticos con actividad/publicaciones recientes; por ello `proyectos.enabled=false`. Los anuncios urbanísticos que el Ayuntamiento publique en su tablón sí quedan dentro de `anuncios`. Licencias no tiene un registro público verificado (`licencias.enabled=false`).

## Pruebas

`python -m unittest municipio.test_viana_de_cega` pasa. Las pruebas validan el manifest, una publicación no urbanística y el recorrido de dos páginas mediante el lector compartido Gestiona.
