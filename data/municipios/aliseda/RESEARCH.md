# Aliseda: fuentes municipales

## Tablón de anuncios

- Fuente oficial capturada: [Tablón de anuncios de la Sede Electrónica del Ayuntamiento de Aliseda](https://aliseda.sedelectronica.es/board/), plataforma Gestiona. Se configura el lector compartido (`anuncios.enabled: true`) porque el tablón usa paginación Wicket «Mostrar más».
- Lectura en vivo: 6 de diciembre de 2026. Se visitó la portada del tablón y se siguió una petición AJAX de «Mostrar más» (2 páginas/listados en total; 1 clic). Se recogieron 13 anuncios y el lector informó `truncated: false`; `anuncios_state.json` registra `complete: true`.
- Los 13 registros tienen título, URL oficial del documento, fecha de publicación, expediente, categoría original (`Anuncios`), procedimiento y descripción. Las fechas publicadas abarcan de `2025-02-06` a `2026-11-12`. No se aportó fecha de fin en los registros. La categoría no se usó para filtrar. Hay anuncios de empleo y subvenciones entre los temas observados.
- La captura íntegra de datos y el estado se preservaron en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` para esta ejecución. La web municipal enlazada como [Ayuntamiento de Aliseda](https://www.aliseda.es/municipio) devolvió HTTP 403 a la lectura pública automatizada; no impidió consultar el tablón oficial de la sede.
- El [Boletín Oficial de la Provincia de Cáceres](https://bop.dip-caceres.es/) es un boletín provincial general, no un espejo municipal dedicado, por lo que queda fuera de esta captura. DOE y BOP siguen siendo útiles para publicaciones oficiales concretas, pero no se contabilizan como tablones incompletos.

## Planeamiento y proyectos

- La Junta de Extremadura mantiene [SITEX, seguimiento del planeamiento urbanístico](https://sitex.juntaex.es/SITEX/planeamiento?ptofigura=39801) y fichas de figuras, y el DOE publica acuerdos municipales (por ejemplo, [modificación puntual n.º 6 del Proyecto de Delimitación de Suelo Urbano](https://doe.juntaex.es/otrosFormatos/html.php?anio=2026&doe=1380o&xml=2026081237)). El municipio no dispone, en las fuentes verificadas, de un inventario municipal completo y descargable de expedientes de planeamiento; SITEX y el DOE son publicaciones autonómicas que no demuestran una lista íntegra de proyectos activos del ayuntamiento. Por eso `proyectos.enabled: false` evita representar como completo un inventario parcial. La cobertura de proyectos no está habilitada.
- `licencias.enabled`, `schedule.enabled` y `geocode.jitter_missing` se mantienen, respectivamente, en `false`, `false` y `false`; no se verificó un registro público municipal de licencias ni una fuente de calendario que justifique esas capturas.
