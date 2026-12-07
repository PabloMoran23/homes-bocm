# Garrovillas de Alconétar: fuentes municipales

## Captura de anuncios

- **Tablón municipal oficial (Gestiona):** <https://garrovillasdealconetar.sedelectronica.es/board/>
- **Sede y portada:** <https://garrovillasdealconetar.sedelectronica.es/info.0>
- **Resultado en vivo:** 9 anuncios, 1 página inicial, 0 clics de «Mostrar más», `truncated=false` y `complete=true`, consultado el 2026-12-06. La portada y el tablón mostraron los mismos anuncios. No apareció control de paginación ni un enlace a archivo histórico en el tablón consultado.
- **Fechas de publicación expresas:** desde 2023-07-07 hasta 2026-11-18. El tablón proporciona título, expediente, procedimiento, categoría, descripción, fecha de publicación y enlace de vista previa del documento. No proporcionó fecha de fin. Los nueve registros conservan `categoria=Anuncios` y el procedimiento original; el pipeline los marca `pendiente` para clasificación.
- **Contenido observado:** selecciones de personal, subvenciones, información de producción fotovoltaica, oferta pública de empleo y delegaciones de competencias. Se capturaron todos los registros devueltos, sin filtros por materia o fecha.
- **Evidencia local:** `evidence/official-board.html`, `evidence/official-home.html`, `evidence/anuncios.jsonl`, `evidence/anuncios_state.json` y `evidence/live-capture-report.json`.

La sede identifica enlaces al perfil de contratante (`https://garrovillasdealconetar.sedelectronica.es/contractor-profile-list`) y al portal de transparencia (`https://garrovillasdealconetar.sedelectronica.es/transparency`). El perfil de contratante es un servicio de contratación separado, no el tablón municipal. La consulta de transparencia no se identificó como un segundo tablón o archivo de anuncios.

El Ayuntamiento publica también avisos y comunicaciones en **Garrovillas de Alconétar Informa**: <https://www.bandomovil.com/garrovillasdealconetar>. Es un canal informativo externo con archivo paginado, no el tablón electrónico ni un boletín oficial municipal identificado; algunos avisos remiten expresamente a las bases del tablón o la sede. Se deja como enlace útil y no se suma como feed de anuncios oficiales. El Boletín Oficial de la Provincia de Cáceres es un boletín provincial general, sin un archivo dedicado a Garrovillas, y queda fuera de esta captura. Ejemplo de publicación BOP con enlace a la sede: <https://bop.dip-caceres.es/bop/services/boletines/contenidoPdfIdBolentin?idBoletin=5823#page=51>.

## Planeamiento y proyectos

- **Registro oficial SITEX / Junta de Extremadura:** <https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/39631>
- La ficha consultada identifica la modificación n.º 9 de las Normas Subsidiarias (referencia NNSS.M-010), estado «Vigente», depósito 15/09/2021 y publicación de aprobación definitiva en DOE el 24/09/2021. Evidencia local: `evidence/sitex-planning-record-39631.html`.
- SITEX acredita instrumentos concretos, pero en la revisión no se verificó un listado municipal completo, paginado y recorrible que permita mantener un feed fiable de todos los proyectos de planeamiento. Por eso `proyectos.enabled=false`; la ficha es un enlace de referencia, no un inventario presentado como completo.
- No se verificó un registro público fiable de licencias. `licencias.enabled=false`. `schedule.enabled=false` y `geocode.jitter_missing=false`.

## Cobertura y pruebas

El tablón respondió públicamente y la captura en vivo produjo 9 registros completos. No se detectaron páginas adicionales, errores ni cap de lectura. La cobertura se limita al tablón oficial accesible y no afirma incluir el canal informativo, el perfil de contratación, el BOP provincial general u otras fuentes no dedicadas al tablón. Las pruebas deterministas verifican un anuncio de empleo no urbanístico, el mantenimiento de sus metadatos originales y el seguimiento de una segunda página mediante el lector compartido.
