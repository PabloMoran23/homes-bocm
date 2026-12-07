# La Seca — INE 47158

Investigación y captura pública: 7 de diciembre de 2026.

## Tablón municipal

- [Tablón oficial de la Sede Electrónica](https://laseca.sedelectronica.es/board/) — HTTP 200. Gestiona muestra dos anuncios vigentes en una página; el control «Mostrar más» no aparece y el lector compartido termina sin truncamiento. No hay un enlace ni control de archivo histórico en la página del tablón. El listado de la portada de la sede enlaza al mismo tablón.
- [Sede electrónica](https://laseca.sedelectronica.es/info.0) — identifica el servicio «Tablón de anuncios». El sitio municipal alojado por la Diputación también enlaza directamente al mismo tablón en [su portada](https://laseca.ayuntamientosdevalladolid.es/).
- El portal de transparencia de la sede es una colección de categorías de transparencia, no una lista adicional de anuncios municipales. La página municipal «Al día» publica noticias y agenda, no un boletín oficial. No se encontró otra réplica oficial del tablón ni archivo de anuncios expuestos.

Captura viva mediante `municipio.anuncios_runner.update`: 2 filas, 0 clics de paginación, `truncated=false` y estado completo. Se conservan todos los campos que expone Gestiona: ID UUID y URL de documento, título, expediente, procedimiento, categoría, descripción y fecha de publicación. Avisos observados:

- 2026-11-12 — `BOPVA-A-2026-03310`, expediente `221/2026`, procedimiento «Aprobación o Modificación de Ordenanza Fiscal Reguladora», categoría «Anuncios», aprobación definitiva de modificación de ordenanza del ICIO.
- 2026-10-28 — `COMUNICACION`, expediente `265/2026`, procedimiento «Procedimiento Genérico», categoría «Anuncios», campaña de matanzas domiciliarias.

No se completa la cobertura con el BOP provincial general ni con el perfil independiente de contratación. La sede ya publica su propia copia de los avisos del Ayuntamiento en el tablón capturado; el resto de contenidos de esas fuentes provinciales queda fuera del ámbito municipal de este adaptador.

## Planeamiento y proyectos

- [PLAU — documentos públicos de La Seca](https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&bIncluirHist=S&pager.sortname=fPublicacion&pager.sortindex=-3&provincia=47&municipio=158) — archivo oficial de la Junta de Castilla y León, enlazado desde la portada municipal. La consulta se hizo con `bIncluirHist=S` para incluir el archivo histórico.
- [Visor oficial de planeamiento vigente](https://idecyl.jcyl.es/siur/index.html?id=47158) — enlace del propio PLAU. Es un visor, no un inventario de actuaciones con geometría verificable.

La respuesta viva del PLAU tuvo 14 documentos y una página (tamaño del listado: 15), sin página siguiente. Se capturaron los 14 como documentos de planeamiento municipal, sin filtrar instrumentos o antigüedad: publicación entre 1997-09-03 y 2023-04-03, fecha de acuerdo explícita en los 14 registros y enlace documental directo en 12. Los dos proyectos de la Actuación Aislada AA-10 no exponen enlace individual al documento en el listado. El inventario no aporta geometrías; no se inventan coordenadas. Las fechas, libro e instrumento originales se preservan.

La descarga de proyectos produce 14 registros (`publication_ready=false`). La captura del tablón y la salida de proyectos quedan guardadas en `evidence/anuncios.jsonl`, `evidence/anuncios_state.json` y `evidence/proyectos.jsonl`.

## Cobertura restante y validación

No se verificó un registro público de licencias concedidas, por lo que `licencias.enabled=false`. La captura oficial de planeamiento es documental y no tiene una geometría apta para publicación cartográfica; por eso `schedule.enabled=false` y todos los registros quedan `publication_ready=false`. `geocode.jitter_missing=false`.

No se detectó una página fallida, bucle, límite alcanzado ni página omitida en el tablón o en el listado PLAU consultado. El archivo histórico está disponible en PLAU y fue incluido. El tablón Gestiona no ofrece públicamente un archivo histórico en la página examinada; la integridad del estado completo se refiere a los anuncios que el tablón expone en esta lectura.

Validación determinista: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_la_seca -v` — 3 tests correctos. Los tests cubren un aviso municipal no urbanístico, la lectura de más de una página Gestiona y el parseo estable de metadatos/URL de PLAU.
