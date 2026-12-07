# Barajas de Melo — captura municipal

Investigación y capturas en vivo realizadas el 2026-12-07. INE `16027`, provincia de Cuenca, Castilla-La Mancha.

## Fuentes oficiales de anuncios

- [Tablón de anuncios de la sede electrónica](https://barajasdemelo.sedelectronica.es/board/) — HTTP 200; es el tablón Gestiona municipal. La captura del 2026-12-07 recorrió una página, no encontró control de paginación y devolvió 4 avisos (`clicks: 0`, `truncated: false`, `complete: true`). No aparece una opción de archivo histórico en la página consultada. El lector compartido conserva la identidad estable Gestiona, título, URL de previsualización, expediente, descripción, categoría y procedimiento; registra solo fechas que figuran explícitamente.
- [Sede electrónica, inicio](https://barajasdemelo.sedelectronica.es/) y [tablón municipal en la web alojada por Diputación de Cuenca](https://barajasdemelo.dipucuenca.es/index.php/joomla/2014-01-17-01-10-07) — ambas enlazan al mismo tablón `barajasdemelo.sedelectronica.es/board/`; la página de Diputación no ofrece un segundo listado ni un archivo. Es un espejo de navegación, sin registros adicionales.
- El [portal municipal de Diputación de Cuenca](https://barajasdemelo.dipucuenca.es/) también enlaza la sede como tablón y separa el [Perfil del Contratante](https://contrataciondelestado.es/). Este servicio de contratación es independiente, por tanto no forma parte del tablón municipal capturado. El [Boletín Oficial de la Provincia de Cuenca](https://www.dipucuenca.es/bop) es un boletín provincial general; no se incluye como tablón dedicado ni como feed municipal.

## Resultado del tablón

La captura local está preservada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. `municipio.anuncios_runner.update` terminó con `status: ok`, 4 avisos, 0 clics, sin truncamiento. Los cuatro quedan `clase: pendiente` para clasificación posterior.

| Fecha publicada | Título | Expediente | Categoría | Procedimiento |
| --- | --- | --- | --- | --- |
| 2025-01-24 | LISTA DEFINITIVA DE CANDIDATOS A JURADO | 39/2023 | Anuncios | Procedimiento Genérico |
| 2023-11-14 | ANUNCIO CARTEL INFORMATIVO - PUBLICIDAD WEB | 141/2018 | Ayudas y Subvenciones | Subvención solicitada a otra Administración |
| 2020-02-25 | ANUNCIO DOCM HUESUN | 242/2018 | Anuncios | Licencias Urbanísticas |
| 2020-02-25 | INFORMACIÓN PÚLICA SOLICITUD LICENCIA DE OBRA PLANTA FOTOVOLTAICA | 242/2018 | Anuncios | Licencias Urbanísticas |

Las páginas de origen no exponen fecha de fin para estos registros. Cada aviso conserva su URL absoluta `https://barajasdemelo.sedelectronica.es/preview-document/<documento_id>` como enlace oficial de detalle. No se asignaron fechas no publicadas. El listado mezcla asuntos de jurado, subvenciones y urbanismo; no se filtró por tema.

La cobertura refleja los avisos que la sede publica actualmente en su listado. No se encontró una ruta de archivo para avisos retirados; no se afirma cobertura histórica de anuncios ya no expuestos. No se encontraron otros tablones municipales dedicados.

## Feed oficial de planeamiento

- [Acuerdos de expedientes de urbanismo](https://urbanismo.castillalamancha.es/acuerdos-expedientes) — feed público de la Dirección General de Planificación Territorial y Urbanismo de Castilla-La Mancha. La consulta en vivo `?title=Barajas` indica `Mostrando 1 - 6 de 6 expediente/s encontrados`; el filtro municipal deja seis registros y una página. Cada fila incluye título, municipio, fecha de acuerdo, página detalle y PDF oficial.
- La [página de planeamiento municipal de la Junta](https://urbanismo.castillalamancha.es/planeamiento/planeamiento-municipal/instrumento-planeamiento-municipal) y su [visor](https://castillalamancha.maps.arcgis.com/apps/webappviewer/index.html?id=e97e8c22f2044b1187051687f8f64d88) ponen a disposición instrumentos de planeamiento. La [base estatal de planeamiento municipal de Castilla-La Mancha](https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/planeamiento-urbanistico/2024_06_27_Castilla-La-Mancha.pdf#page=6) identifica un Plan General (2013). Se mantiene el feed de acuerdos como salida normal de proyectos; no se crea un segundo registro duplicado del plan a partir de un inventario general.

El resultado vivo está preservado en `evidence/proyectos.jsonl`: 6 acuerdos, `reported_total: 6`, `truncated: false`, sin geometría publicada. Las fechas explícitas de acuerdo son 2021-09-03, 2021-06-18, 2020-12-30, 2020-07-15 y dos acuerdos 2019-12-27. Los títulos y adjuntos en el JSONL proceden del feed, incluidos la calificación de la PFV HUESUN I y las obras para nave, porche, línea eléctrica y acometidas de agua potable. No se inventan coordenadas.

## Cobertura restante y validación

La sede no ofrece un registro público de licencias concedidas, así que `licencias.enabled: false`. `schedule.enabled: false` y `geocode.jitter_missing: false`.

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_barajas_de_melo` — 5 pruebas pasaron. Cubren la conservación de un anuncio de empleo (no urbanismo), paginación y deduplicación del tablón, metadatos/adjuntos del feed de planeamiento y paginación de más de una página.
- Captura de avisos en vivo mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`: `status: ok`, 4 avisos, 0 clics, completa.
- Captura de planeamiento mediante el adaptador en `evidence/proyectos.jsonl`: `status: ok`, 6 acuerdos, todos los resultados verificados, sin truncamiento.
