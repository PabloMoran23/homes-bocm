# Valtierra: fuentes municipales

## Tablones y cobertura

El Ayuntamiento indica en su [tablón histórico](https://www.valtierra.es/actualidad/tablon/) que los anuncios se publican en la sede electrónica desde enero de 2026. La sede identifica el tablón como “Tablón de Anuncios Electrónico” y ofrece los anuncios vigentes, un archivo público y un RSS:

- [Tablón electrónico vigente](https://sedeelectronica.valtierra.es/tablondeanuncios/default.aspx): 24 anuncios en la captura del 2026-12-06. Incluye todos los asuntos; no se usan filtros de área ni texto.
- [Archivo de anuncios publicados](https://sedeelectronica.valtierra.es/tablondeanuncios/default.aspx?pub=false): 3 páginas, 30 + 30 + 15 = 75 anuncios. Se recorrió el selector de página ASP.NET enviando el estado de formulario público. El RSS [oficial](https://sedeelectronica.valtierra.es/tablondeanuncios/tablon_rss.aspx) se verificó como enlace adicional, pero no se usa como lista exhaustiva porque es un feed limitado y solapa el tablón.
- [Archivo histórico del sitio municipal](https://www.valtierra.es/actualidad/tablon/): tabla completa de 63 entradas. Las fechas no están publicadas en esa tabla; se conservaron vacías. Se guardaron los títulos y todos los enlaces a documentos relacionados.
- [Página municipal “Tablón malo”](https://www.valtierra.es/actualidad/tablon-2/): tabla de 26 entradas. Es una versión histórica parcialmente solapada; se incluyeron sus enlaces y se deduplicaron los documentos coincidentes con las otras páginas municipales.

La captura combinó las listas y conservó 162 anuncios con identificadores únicos: 24 vigentes, 75 del archivo electrónico y entradas de ambos archivos municipales; 12 referencias de espejo con coincidencia inequívoca se incorporaron al registro correspondiente. Se visitaron las cuatro páginas de listas y las 99 fichas de anuncio electrónico enlazadas: 105 páginas HTML en total. El estado de captura quedó `complete: true`, sin páginas fallidas ni límites alcanzados. La evidencia descargada está en `evidence/source-html/`; la salida normalizada de `anuncios_runner.update` está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

En las 99 fichas electrónicas hay fechas explícitas de publicación y fin, código de anuncio y texto de exposición. Las fechas de publicación cubren 2025-04-15 a 2026-11-23 y las fechas de fin 2025-04-15 a 2027-06-26. Se recogieron 386 enlaces de adjuntos en 159 registros. Las fichas no exponen una categoría, expediente o procedimiento por registro, ni una descripción textual adicional; no se infirieron esos campos. Las entradas web antiguas no publican fechas en sus filas.

Las áreas disponibles como filtro del portal son acuerdos y resoluciones municipales, bandos, convocatorias y concursos, edictos, empleo público, anuncios de otras administraciones y otros anuncios. El lector consulta “Todas las áreas”; por tanto también conserva avisos no urbanísticos, empleo, ayudas, ordenanzas, subastas y anuncios de otras clases.

La web municipal enlaza anuncios del [Boletín Oficial de Navarra](https://bon.navarra.es/) y del [Portal de Contratación de Navarra](https://portalcontratacion.navarra.es/). Se conservan esos enlaces cuando aparecen en un aviso municipal, pero no se recorren los boletines generales ni las plataformas de contratación independientes: no son tablones municipales dedicados. No se encontró una réplica municipal adicional alojada por una diputación.

## Planeamiento, licencias y otros pasos

La [sección municipal de transparencia urbanística](https://www.valtierra.es/transparencia/informacion-sobre-ordenacion-territorial-urbanismo-medio-ambiente-y-vivienda/) describe información legalmente exigible, pero no publica un inventario consultable de expedientes de planeamiento ni un feed de actuaciones. La referencia oficial del [Sistema de Información Urbanística de Navarra](https://gobiernoabierto.navarra.es/es/transparencia/informacion-materia-urbanismo) sirve para consultar instrumentos vigentes, pero no se verificó un feed municipal de proyectos o actuaciones para la captura normal de proyectos. Por ello `proyectos.enabled` permanece en `false`; los anuncios de planeamiento que aparecen en los tablones sí se capturan. No se verificó un registro público fiable de licencias concedidas, así que `licencias.enabled` es `false`. La programación está desactivada y no se aplican coordenadas aproximadas.

