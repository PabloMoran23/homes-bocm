# Paterna del Campo — INE 21056

Comprobación en vivo: 2026-12-05. Las publicaciones y fechas de este informe se limitan a lo expuesto directamente en las fuentes oficiales; no se han inferido fechas de fin.

## Fuentes municipales y alcance

- Tablón oficial Gestiona: <https://paternadelcampo.sedelectronica.es/board/>. La lectura directa devuelve cinco anuncios en una lista, sin control «Mostrar más» ni enlace visible a archivo.
- Inicio de la sede, con un módulo municipal separado «Tablón de anuncios» y botón «Más publicaciones»: <https://paternadelcampo.sedelectronica.es/>. Desde este entorno la ruta redirige a `/info` y después a rutas `/info.N` que vuelven a redirigir a sí mismas; no se pudo leer el módulo ni avanzar su paginación.
- Se intentaron también las rutas oficiales `/info`, `/info.0` y `/info.1`. No hubo una página utilizable ni se identificó un archivo histórico municipal independiente.
- La búsqueda indexada del propio dominio muestra registros adicionales que no aparecen en la lectura actual de `/board/`, incluidos «ACTA PROCESO SELECCIÓN LIMPIADORA» (04/09/2026), «EDICTO DE COBRANZA EJERCICIO 2026» (31/07/2026) y «PADRONES Y LISTAS COBRATORIAS 2026» (31/07/2026). Son pistas verificables de la fuente oficial, pero no se incorporan como filas porque la página actual, sus documentos y sus enlaces no pudieron validarse directamente.
- No se localizó un espejo municipal dedicado en Diputación de Huelva. El BOP provincial general y el perfil independiente de contratación no se incluyen: no son el tablón o archivo municipal dedicado.

La cobertura de anuncios queda **parcial**. El adaptador consulta el listado Gestiona con `municipio.gestiona_board.read_board` y prueba el módulo de portada. Si la portada no responde o su paginador no puede verificarse, conserva los registros del tablón y devuelve `truncated: true`; por ello el runner escribe `complete: false`. Las categorías y fechas no se usan como filtros. El lector compartido todavía puede tratar como final una respuesta AJAX con nuevas filas y sin botón «Mostrar más» aunque no haya una confirmación explícita de fin; el resultado de esta captura sigue marcado parcial y no se declara completo.

## Captura de `/board/`

La respuesta directa tuvo estado HTTP 200 y visitó una página: cero clics, cinco filas, sin paginación. Fechas de publicación expresas: 2026-12-04, 2026-10-29, 2026-06-29, 2025-02-12 y 2020-06-27. No se expuso fecha de fin en ninguna fila. Los registros ofrecían título, expediente, procedimiento, categoría, URL de vista del documento y, según fila, descripción. No se observaron enlaces de adjuntos separados. Los IDs son hashes estables del host Gestiona y UUID del documento.

| Publicación | Fecha | Expediente | Categoría | URL oficial |
|---|---|---|---|---|
| EDICTO | 2026-12-04 | Mis Documentos | Urbanismo | <https://paternadelcampo.sedelectronica.es/preview-document/f5c7318a-e266-4d0b-a186-9969f18cf585> |
| 3. ANUNCIO OFERTA EMPLEO PUBLICO | 2026-10-29 | 394/2026 | Anuncios | <https://paternadelcampo.sedelectronica.es/preview-document/3b185301-6adf-4de5-8b54-614618682276> |
| Anuncio Cobranza IAE | 2026-06-29 | 442/2026 | Anuncios | <https://paternadelcampo.sedelectronica.es/preview-document/3fb81037-dfcc-4108-bfaf-c2f7c1ed0de1> |
| LISTA CANDIDATOS JURADO | 2025-02-12 | 713/2024 | Anuncios | <https://paternadelcampo.sedelectronica.es/preview-document/6f3c12be-139e-4ee7-aa16-cbeda9e7205a> |
| CERTIFICADO 2020-0069 [Certificado Secretaria 03] | 2020-06-27 | PLN/2020/6 | Órganos de gobierno | <https://paternadelcampo.sedelectronica.es/preview-document/5e8e5d69-eadc-4b80-b377-624d13c2a422> |

## Planeamiento y otros flujos

La web municipal enlaza las galerías del [PGOU provisional](https://www.paternadelcampo.es/es/pgou-provisional/), [PGOU avance](https://www.paternadelcampo.es/es/pgou-avance/) y [PGOU de aprobación inicial](https://www.paternadelcampo.es/es/pgou-aprobacion-inicial/). Son documentos de fases del plan, no un registro verificable de actuaciones o expedientes de planeamiento; por ello `proyectos.enabled: false`. No se verificó un registro público fiable de licencias concedidas. `licencias.enabled: false`, `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Evidencia y validación

- Captura hecha con `municipio.anuncios_runner.update` y `manifest._output_dir` apuntando a `evidence/`.
- Resultado del runner: `status=ok`, cinco filas, cero clics, `truncated=true`, `complete=false`. La captura se limita al `/board/` porque el módulo de portada no fue accesible. Evidencia: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- Pruebas deterministas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_paterna_del_campo -v` — dos pruebas correctas. Cubren avisos de empleo, bando y urbanismo en tres páginas simuladas, además de conservar filas y marcar captura parcial cuando la portada no responde.
