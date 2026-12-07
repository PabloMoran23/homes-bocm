# Cabranes — INE 33009

Investigación y captura: 6 de diciembre de 2026.

## Tablón municipal

El portal municipal enlaza el tablón electrónico, su histórico de anuncios retirados, RSS y el acceso al tablón anterior al 13 de mayo de 2025. Se capturaron las listas oficiales siguientes, sin filtrar asunto, categoría o fecha:

- [Tablón electrónico actual](https://cabranes.sedelectronica.e-ayuntamiento.es/tablondeanuncios/) y su [lista de anuncios](https://cabranes.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx): 5 anuncios vigentes.
- [Histórico de anuncios retirados](https://cabranes.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx?pub=false): 30 anuncios.
- [RSS oficial](https://cabranes.sedelectronica.e-ayuntamiento.es/tablondeanuncios/tablon_rss.aspx): 5 elementos, duplicados de la lista vigente; se usa como segunda fuente y se deduplica por el ID de anuncio.
- [Tablón anterior al 13/05/2025](https://cabranes.sede.e-ayuntamiento.es/action/infopublica?method=enter): 19 anuncios distribuidos en dos secciones que aparecen en la misma página: «Información Pública» (2) y «01. Ayuntamiento de Cabranes» (17).

Resultado: **54 anuncios únicos**. Se visitaron 4 páginas de listas/feeds y 54 páginas de detalle; las 54 filas tienen fecha de publicación y enlace(s) de adjuntos. Treinta y cinco filas del tablón electrónico incluyen fecha fin; las 19 del tablón anterior incluyen descripción y categoría original, sin fecha fin publicada. El intervalo de fechas de publicación observado es 2022-12-28 a 2026-12-02. El nuevo tablón proporciona fecha fin y código de anuncio; no muestra procedimiento ni categoría en las páginas consultadas. No se asignaron fechas ausentes.

El portal expone una «Versión accesible» de los detalles en el [mirror de Sedipualba/Inclusite](https://eadmin--dipualba--es.accesible.inclusite.com/tablondeanuncios/anuncio.aspx?entidad=33009&id=5525). La URL de detalle probada devolvió **HTTP 502**. El tablón canónico, sus detalles, el RSS y el archivo anterior respondieron correctamente; el reader conserva los 54 anuncios recuperados y marca `truncated: true` por este mirror inaccesible. No se identificó un listado independiente de anuncios en ese endpoint de accesibilidad.

La captura real mediante `municipio.anuncios_runner.update` escribió `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: 54 filas, `clicks: 4`, `complete: false` por el mirror 502. Las listas consultadas no ofrecían paginación en esta lectura. El reader sigue enlaces siguientes y postbacks de ASP.NET si el sitio los expone; el test sintético cubre una segunda página.

Las páginas municipales de [documentos sometidos a información pública](https://www.cabranes.es/documentos-sometidos-a-informacion-publica) y [ordenanzas](https://www.cabranes.es/ordenanzas-municipales) remiten al tablón actual. No se capturó el BOPA general ni un servicio de contratación independiente: son fuentes separadas, no tablones municipales adicionales.

## Planeamiento y proyectos

La página municipal de [Normativa Urbanística](https://www.cabranes.es/en/normativaurbanistica) publica un inventario distinto del tablón: el Estudio de Detalle UE-Ps 4 «Parque Santolaya», el PGO, el Catálogo Urbanístico (CAU) y normas urbanísticas anteriores. La página enlaza el [Registro de Planeamiento y Gestión Urbanística de Asturias](https://www54.asturias.es/rpgur/action/publico/busquedaConsulta?method=listPublico), con fichas oficiales para el [PGO de Cabranes](https://www54.asturias.es/rpgur/action/publico/gestionConsulta?method=retrieve&idInstrumento=1882) y el [CAU](https://www54.asturias.es/rpgur/action/publico/gestionConsulta?method=retrieve&idInstrumento=2926). Se capturaron cuatro registros en `evidence/proyectos.jsonl` y sus documentos enlazados.

Las fichas regionales califican PGO y CAU como vigentes. En ambas constan el acuerdo definitivo de 2018-07-12 y su publicación BOPA de 2018-10-31; la ficha enlaza además la publicación del texto refundido de 2020-03-06. El estudio y las normas anteriores no muestran fecha explícita en el inventario capturado. Las cuatro filas quedan con `publication_ready: false` y `geometry_status: unavailable`; no se fabricaron coordenadas.

El perfil del contratante del portal es un acceso a contratación, fuera de la captura del tablón. `licencias.enabled` permanece desactivado; no se verificó un registro público fiable de licencias. `schedule.enabled` y `geocode.jitter_missing` están desactivados.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_cabranes -v`: 7 tests correctos. Incluyen un aviso de empleo no urbanístico, deduplicación del RSS, secciones del archivo anterior, metadatos/adjuntos, un lector con segunda página y manejo de lista vacía no confirmada.
