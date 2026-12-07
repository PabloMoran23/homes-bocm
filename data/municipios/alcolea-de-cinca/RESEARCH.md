# Alcolea de Cinca — fuentes y captura

## Tablón municipal

- Fuente principal oficial: [Tablón de anuncios de la Sede Electrónica](https://alcoleadecinca.sedipualba.es/tablondeanuncios/default.aspx).
- Archivo oficial de anuncios retirados: [Histórico de anuncios retirados](https://alcoleadecinca.sedipualba.es/tablondeanuncios/default.aspx?pub=false). La propia interfaz expone selector de años 2011–2026 y selector de páginas; se consultaron todos los años disponibles, también los que devolvieron una lista vacía.
- Feed oficial adicional, útil para seguimiento de anuncios actuales: [RSS del tablón](https://alcoleadecinca.sedipualba.es/tablondeanuncios/tablon_rss.aspx). El RSS solo devuelve los anuncios actuales recientes; la captura usa el tablón completo y el archivo HTML para la unión más amplia.
- Cada ficha pública sigue la forma `https://alcoleadecinca.sedipualba.es/tablondeanuncios/anuncio.aspx?id=<id>` y sus documentos se enlazan desde `https://alcoleadecinca.sedipualba.es/tablondeanuncios/documento.aspx`.

Implementación: lector municipal Sedipualba en `municipio/adapters/alcolea_de_cinca.py`. Lee la lista actual, aplica el filtro de cada año del histórico con el formulario público, recorre las páginas expuestas y visita las fichas para recuperar adjuntos. Deduplica por el ID oficial del anuncio, con identidad estable derivada del dominio oficial y ese ID. No filtra por tema, palabra, categoría o fecha. «Secretaría» aparece como opción de área del tablón, no como una categoría por anuncio; la tabla pública no muestra categoría o procedimiento individual.

## Captura en vivo

Ejecutada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`.

- Se consultó 1 lista de anuncios actuales, 1 página inicial de descubrimiento del archivo, las 16 búsquedas anuales de 2011 a 2026 y las 82 fichas de anuncio distintas recuperadas. Las búsquedas de 2011–2022 no devolvieron anuncios; se recorrieron las listas de 2023 (1 anuncio), 2024 (25), 2025 (30) y 2026 (14). El lector informa 16 páginas del archivo, sin selector de página adicional en los años filtrados, y ninguna excepción de lectura.
- Resultado: 82 anuncios únicos, 12 vigentes en el tablón y 70 retirados en el archivo; `truncated: false` y `complete: true` en `evidence/anuncios_state.json`.
- La fuente acredita fecha inicial y fecha final de exposición en los 82 registros. El intervalo de fechas iniciales es 2023-12-27 a 2026-12-02; las fechas finales van de 2023-12-28 a 2027-09-14. Se conservaron en formato ISO.
- Las fichas ofrecieron 158 enlaces de adjuntos en total, conservados con sus nombres visibles y URL absoluta. No se hallaron campos individuales de categoría, procedimiento o descripción en la presentación pública revisada.
- No se capturaron el BOP general de Huesca ni la Plataforma de Contratación del Sector Público: son feeds separados, no el tablón municipal ni un archivo dedicado del mismo.

## Planeamiento y otras coberturas

Se revisó el portal municipal y la sede en busca de un inventario o feed municipal fiable y estable de expedientes de planeamiento; no se verificó uno que permita capturar el conjunto de publicaciones de planeamiento como proyectos. Por ello `proyectos.enabled: false`. Los anuncios municipales de planeamiento publicados en el tablón siguen incluidos en anuncios, sin excluir ninguna materia. Licencias y calendario se mantienen desactivados; no se configuró jitter para coordenadas inexistentes.
