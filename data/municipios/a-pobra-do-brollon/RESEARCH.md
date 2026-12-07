# A Pobra do Brollón: fuentes oficiales

## Tablón municipal

- Tablón de anuncios de la sede electrónica (Gestiona): <https://concelloapobradobrollon.sedelectronica.es/board/>.
- Página de información oficial de la sede, que identifica el titular como Concello da Pobra do Brollón y enlaza su tablón: <https://concelloapobradobrollon.sedelectronica.es/info.0>.
- Web municipal: <https://concellodapobradobrollon.gal/>. Sus avisos municipales remiten al tablón de la sede electrónica.

El tablón de Gestiona contiene todas las categorías en una lista común. Se usa el lector compartido, sin filtros por categoría, fecha o palabras clave. No se encontró una lista o archivo municipal oficial separado ni un espejo municipal dedicado en la Diputación. El BOP de Lugo es el boletín provincial general: no se incluye como fuente adicional porque no es un archivo dedicado a este municipio. La contratación se anuncia en el propio tablón cuando el ayuntamiento la publica; no se añade una plataforma de contratación independiente.

La captura live se hizo el `2026-12-06` con `municipio.anuncios_runner.update` y `manifest._output_dir` apuntando a `evidence/`. Resultado: 30 anuncios, 3 clics de paginación (cuatro páginas en total), `truncated=false` y `complete=true`. Las 30 filas tienen título, URL de documento, expediente, categoría, descripción y procedimiento; 28 tienen fecha explícita de publicación (de `2015-11-11` a `2026-11-30`) y ninguna fila expone fecha de fin. El resultado incluye las categorías `Anuncios`, `Emprego Público`, `Ordenanzas e regulamentos` y `Órganos de goberno`. Ejemplos capturados:

- “Acta seleccion operario servizos multiples- Programa Reforzo emprego 2026”, categoría “Anuncios”, procedimiento “Seleccións de Persoal e Provisións de Postos”, expediente `679/2026`, fecha publicada `2026-11-30`.
- “Lista definitiva operario servizos multiples, tribunal e data das probas ((Programa Reforzo do emprego 2026)”, categoría “Emprego Público”, expediente `679/2026`, fecha publicada `2026-11-25`.
- “Anuncio de cobranza Servizo de Axuda no Fogar.- Outubro 2026”, categoría “Anuncios”, procedimiento “Padrón Fiscal”, expediente `693/2026`, fecha publicada `2026-11-26`.

El lector obtiene las fechas de publicación y fin, expediente, título, descripción, procedimiento, categoría y URL del documento cuando aparecen en el tablón. No se usan fechas del día de captura como fechas documentales.

La respuesta pública de la página `info.0` produjo una redirección circular en la prueba HTTP directa; la búsqueda pública identifica su contenido y la lista y paginación del tablón `/board/` sí fueron accesibles y verificadas directamente. La captura completa del tablón no tuvo páginas fallidas ni límites alcanzados.

## Planeamiento, licencias y otras fuentes

No se encontró un inventario municipal oficial de expedientes de planeamiento, con documentos y estado, que pueda servir como feed de proyectos. Por ello `proyectos.enabled` queda en `false`; la cobertura de planeamiento se limita a avisos publicados en el tablón general. Tampoco se verificó un registro público fiable de licencias concedidas (`licencias.enabled: false`). El ayuntamiento mantiene noticias y enlaces informativos en su web, pero no se identificó un archivo dedicado y completo de anuncios que amplíe el tablón. La web oficial y el BOP provincial son útiles para consulta contextual, pero no se incorporan como feeds de avisos municipales adicionales.
