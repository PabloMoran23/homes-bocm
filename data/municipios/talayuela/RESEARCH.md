# Talayuela — INE 10180

Verificación en vivo: 7 de diciembre de 2026. Provincia: Cáceres; comunidad
autónoma: Extremadura.

## Tablón oficial

- [Tablón de anuncios de la sede electrónica municipal](https://talayuela.sedelectronica.es/board/)
  — Gestiona público. La sede identifica como contacto
  `ayuntamiento@talayuela.es` y teléfono 927 578 234. La página muestra la
  opción «Mostrando: Todos» y el botón «Mostrar más»; no presenta un enlace a
  archivo histórico independiente.
- [Web oficial del Ayuntamiento](https://www.talayuela.es/).

El manifest dirige el lector compartido Gestiona al tablón anterior. La captura
en vivo visitó la página inicial y siguió una petición AJAX de «Mostrar más»:
**16 avisos, 1 clic, 2 páginas y `truncated: false`**. La lectura no aplicó
filtros temáticos ni de fechas. Los 16 avisos llevan fecha de publicación
explícita, entre **2025-01-16** y **2026-11-24**; ninguno muestra fecha de fin.
El listado registró las categorías originales `Anuncios` (14) y `Ayudas y
Subvenciones` (2). Los 16 incluyen expediente, procedimiento, descripción y
enlace oficial `preview-document` conservados por el lector. Entre los avisos
capturados hay una convocatoria del Pleno y avisos de subvenciones. El lector
no filtra por tema, así que cualquier aviso de empleo, contratación, normas,
urbanismo u otra categoría expuesto por el tablón forma parte de la captura.
`anuncios_state.json` confirma la lectura completa de las filas expuestas en
ese momento.

No se encontró una página pública de archivo histórico diferenciada en la
interfaz del tablón inspeccionada. La captura completa, por tanto, se refiere a
todo el listado público que expuso el tablón en vivo, no a avisos retirados que
no aparezcan allí. No se halló un boletín municipal separado. La sede enlaza al
[Boletín Oficial de la Provincia de Cáceres](https://bop.dip-caceres.es/bop/),
al perfil del contratante y al Sistema Nacional de Publicidad de Subvenciones;
son servicios generales distintos, no tablones/archivos municipales dedicados,
y quedan fuera de esta captura. El BOP y el DOE pueden contener publicaciones
municipales, pero no se incorporan como feeds generales.

## Planeamiento / proyectos

- [Registro Administrativo de Instrumentos de Planeamiento Urbanístico de
  Extremadura (SITEX/RIPU)](https://sitex.juntaex.es/SITEX/ptofiguras/ripu) —
  registro oficial público de la Junta de Extremadura.
- [Detalle SITEX, NNSS.R-002.M-053, Talayuela](https://sitex.juntaex.es/SITEX/planeamiento?ptofigura=41163)
  — enlace de ejemplo de una fila de la fuente.
- [Publicación del DOE sobre la modificación puntual 54](https://doe.juntaex.es/otrosFormatos/html.php?anio=2026&doe=1980o&xml=2026081698)
  — publicación oficial de 2026-10-14, útil como fuente complementaria.

SITEX responde con un registro HTML público estático en una sola página. La
extracción live visitó una página del registro, encontró y deduplicó **23 filas
adscritas exactamente a Talayuela**, y escribió 23 registros al archivo de
proyectos. Se excluyeron las filas supramunicipales que solo mencionan
Talayuela entre varias poblaciones. Cada registro conserva referencia,
instrumento, estado del registro, enlace de detalle y la fecha de depósito
publicada; estas fechas abarcan **2005-11-01 a 2026-12-04** y se guardan como
`fecha_deposito`, no como fecha de aprobación o publicación. No se visitaron
individualmente los 23 detalles ni se descargaron sus documentos. El registro
no acreditó geometría asociada en esta extracción: coordenadas y geometría
quedan nulas, `publication_ready` es falso y no se añade jitter.

Se mantiene `proyectos.enabled: true` porque SITEX es un feed oficial y
consultable de planeamiento; la cobertura aquí es el inventario registral, no
un parcelario ni un feed de licencias. `licencias.enabled` y
`schedule.enabled` están desactivados. La política genérica de entidades anotó
los 23 registros como pendientes por evidencia insuficiente; esto no modifica
el inventario fuente.

## Validación y evidencia

- `python -m unittest municipio.test_talayuela`: 3 pruebas pasaron. Cubren la
  selección de filas del registro, el rechazo de contenido vacío y la captura
  de un aviso no urbanístico a través de dos páginas Gestiona.
- Captura en vivo mediante `municipio.anuncios_runner.update`: 16 avisos;
  `complete: true`, cero errores.
- Captura en vivo mediante `TalayuelaAyuntamientoAdapter.backfill_proyectos`:
  23 filas SITEX.
- Archivos de evidencia del lote local: `evidence/anuncios.jsonl`,
  `evidence/anuncios_state.json` y `evidence/proyectos.jsonl`.
