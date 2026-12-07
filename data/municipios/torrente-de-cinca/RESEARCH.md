# Torrente de Cinca: fuentes municipales

## Anuncios oficiales

- Tablón oficial en la sede electrónica Gestiona: https://torrentedecinca.sedelectronica.es/board/
- La sede de inicio enlaza al mismo tablón: https://torrentedecinca.sedelectronica.es/info.0. El portal municipal confirma en su mapa web la sección “Tablón de anuncios”: https://www.torrentedecinca.es/mapa-web.
- Se comprobó también el tablón publicado en el portal municipal, https://www.torrentedecinca.es/tabl%C3%B3n-de-anuncios. La página expone “Por el momento no existen registros”; no aporta avisos adicionales.
- Captura en vivo ejecutada con `municipio.anuncios_runner.update` y `manifest._output_dir = evidence/`. El lector compartido visitó la portada `/board/`, encontró **1 aviso**, no encontró control de «Mostrar más», registró **0 clics** y terminó `truncated=false` (captura completa de los elementos expuestos por el tablón vigente).
- Aviso expuesto: “Publicación aprobación OEP 2025 BOH 30.01.2025”; categoría original “Empleo Público”; procedimiento “Planificación y Ordenación de Personal”; expediente `36/2025`; descripción “Aprobación OEP 2025”; fecha explícita de publicación `2025-01-30`. Documento: https://torrentedecinca.sedelectronica.es/preview-document/c076a373-e337-487e-9529-f4ac182df283.
- Evidencia local del `update`: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- No se ofrece un archivo histórico desde el tablón o el mapa web consultado. No se incluye el BOP de Huesca general ni el perfil independiente de contratación (enlace oficial desde la sede: https://contrataciondelestado.es/).
- La página del tablón de la Comarca del Bajo/Baix Cinca contiene noticias/convocatorias comarcales y menciona una licitación de Torrente de Cinca (https://www.bajocinca.es/tabl%C3%B3n-de-anuncios); no es un espejo dedicado del tablón municipal y la licitación enlaza con una feed de contratación distinta, por lo que queda fuera de esta captura.

## Planeamiento / proyectos

- El archivo oficial SIUa del Gobierno de Aragón contiene el expediente CPU-22/2012/30, “Torrente de Cinca. Texto refundido del plan general”, de `2012-04-10`: https://idearagon.aragon.es/archivoSIUa/ConsultaDocumento?CODEXP=CPU-22%2F2012%2F30&FECHA=10%2F04%2F2012.
- El inventario oficial SIUa publica el acuerdo del Consejo Provincial de Urbanismo de Huesca de `2023-06-14` relativo a la modificación aislada nº 3 del PGOU, expediente CPU-22/2023/31: https://idearagon.aragon.es/inventarioSIUa/ConsultaDocumento?CODEXP=CPU-22%2F2023%2F31&FECHA=14%2F06%2F2023.
- Se conserva una referencia de planeamiento en `proyectos`; no se asigna geometría ni fechas genéricas no acreditadas.

## Cobertura y límites

La captura representa todos los avisos expuestos por la lista actual del tablón en la lectura comprobada, no un archivo histórico. No se encontró un archivo histórico oficial distinto en las rutas públicas verificadas. No se capturaron BOP general, noticias no identificadas como tablón, ni el perfil independiente de contratación. Licencias y agenda quedan desactivadas; `geocode.jitter_missing` es `false`.
