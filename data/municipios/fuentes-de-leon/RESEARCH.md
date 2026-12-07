# Fuentes de León: fuentes de avisos y planeamiento

Revisión y captura en vivo: **2026-12-06**. Identificador: INE `06055`; provincia: Badajoz; comunidad autónoma: Extremadura.

## Tablones y publicaciones oficiales

| Fuente | URL pública | Resultado de revisión |
|---|---|---|
| Tablón electrónico de la sede municipal (Gestiona) | https://fuentesdeleon.sedelectronica.es/board/ | Fuente principal. El lector compartido leyó la lista completa, encontró 5 avisos y no encontró botón «Mostrar más» ni otra página. La sede también enlaza el resumen público en https://fuentesdeleon.sedelectronica.es/info.0. |
| Tablón del sitio municipal, servicio ofrecido por Diputación de Badajoz | https://fuentesdeleon.es/tablon.php | Página oficial consultada; declara «No hay información». Se incluye en el lector para que futuras publicaciones de este espejo municipal se sumen al tablón Gestiona. |
| Feed Atom del tablón municipal | https://fuentesdeleon.es/atomtablon.php | Feed oficial consultado; estaba vacío (sin elementos `<entry>`). Capturado como segundo espejo, sin duplicados. |
| Portada municipal | https://fuentesdeleon.es/ | Enlaza el tablón de la web municipal, la sede electrónica y el perfil del contratante. El bloque de avisos de portada también indicaba que no había información. |

El Ayuntamiento publica el tablón electrónico activo en la sede Gestiona. La lectura del 6 de diciembre de 2026 devolvió 5 avisos; todos quedaron como `pendiente` para clasificación posterior, sin filtro temático. Los 5 llevan título, URL de previsualización, expediente, categoría, procedimiento, descripción y fecha de publicación documentada. Las fechas encontradas son `2026-12-03`, `2026-11-25`, `2026-11-24`, `2026-11-20` y `2026-04-13`. La fuente no mostró fecha de fin ni enlaces de adjuntos separados de la previsualización del documento. Los avisos incluyen empleo público, cuenta general/presupuesto y normativa, además de cualquier otro asunto expuesto.

La captura ejecutada con `municipio.anuncios_runner.update` escribió 5 filas y estado `complete: true` en [evidence/anuncios.jsonl](../../../evidence/anuncios.jsonl) y [evidence/anuncios_state.json](../../../evidence/anuncios_state.json). El estado suma 2 peticiones a los espejos del sitio municipal; la sede Gestiona no necesitó clic de paginación. Las tres fuentes públicas respondieron. No se encontró un archivo histórico de anuncios retirados en esos tablones; la sede expone el tablón vigente. El feed Atom y la página municipal estaban vacíos, por lo que no se consideran avisos perdidos ni una razón para truncar la lectura actual.

El perfil del contratante está enlazado desde la portada a https://contrataciondelestado.es/. Es un servicio de contratación separado, por lo que no se añade como fuente de anuncios municipales. Las publicaciones generales del Boletín Oficial de la Provincia de Badajoz y del Diario Oficial de Extremadura tampoco se agregan como tablones municipales; los espejos municipales observados quedan cubiertos arriba.

## Planeamiento municipal

La Junta de Extremadura ofrece el Registro Administrativo de Instrumentos de Planeamiento Urbanístico y Ordenación Territorial SITEX: https://sitex.juntaex.es/SITEX/ptofiguras/ripu. La tabla pública carga todas sus filas en una respuesta HTML (3.240 filas observadas), sin paginación servidor; se seleccionan únicamente las filas cuyo ámbito municipal es Fuentes de León. El registro contiene 12 figuras para el municipio en la lectura revisada. Se habilita `proyectos` y se conserva para cada figura su referencia, expediente/depósito, estado, enlace de ficha y fecha de depósito cuando la tabla la da. No se asigna esa fecha a publicación ni aprobación; la tabla de registro no ofrecía esas fechas para todas las entradas. Las fechas de depósito documentadas cubren `2011-01-04`, `2012-09-20`, `2013-07-08`, `2014-04-02`, `2014-11-11`, `2018-08-17`, `2021-07-05` y `2021-11-24`.

Enlaces oficiales de ficha encontrados en el registro, entre otros: https://sitex.juntaex.es/SITEX/planeamiento?ptofigura=40179 (NNSS.M-013), https://sitex.juntaex.es/SITEX/planeamiento?ptofigura=39928 (NNSS.M-012) y https://sitex.juntaex.es/SITEX/planeamiento?ptofigura=39698 (NNSS.ED-002). La cobertura del adaptador corresponde a las 12 filas municipales del registro tabular; no obtiene geometrías ni infiere fechas de aprobación/publicación que no están en esas filas. SITEX también contiene instrumentos de alcance territorial que pueden incluir a Fuentes de León; el inventario de proyectos de este adaptador se limita deliberadamente a las filas cuyo municipio es Fuentes de León.

No se ha verificado un registro público municipal de licencias concedidas ni un calendario oficial de publicaciones. Por ello `licencias.enabled` y `schedule.enabled` se mantienen en `false`; `geocode.jitter_missing` queda en `false`.
