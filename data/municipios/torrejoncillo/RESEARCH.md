# Torrejoncillo: fuentes y captura

## Tablón municipal

- Fuente oficial capturada: [Tablón de anuncios de la sede electrónica](https://torrejoncillo.sedelectronica.es/board/).
- La [portada de la sede](https://torrejoncillo.sedelectronica.es/info.0) enlaza el tablón y lo muestra como «Tablón de anuncios».
- Plataforma Gestiona (`torrejoncillo.sedelectronica.es`). Se usa `municipio.gestiona_board.read_board`; el manifest fija `anuncios.enabled: true` y la URL oficial `/board/`.
- Captura en vivo de 2026-12-06: una página HTML consultada, cero pulsaciones de paginación, dos anuncios distintos, `truncated: false` y `complete: true`. El tablón no expuso enlaces de «mostrar más» ni otra página de resultados en esta lectura.
- Anuncios recuperados (las URL de documento son las páginas oficiales de vista previa):
  - «PUBLICACION_DOE oferta de empleo público 2026», categoría original `Empleo Público`, procedimiento `Planificación y Ordenación de Personal`, expediente `418/2026`, publicado `2026-06-12`. [Documento](https://torrejoncillo.sedelectronica.es/preview-document/1a14a6f6-41a2-4804-a0b5-9be2c367fd7b).
  - «LISTA DEFINITIVA DE CANDIDATOS A JURADO BIENIO 2025_2026», categoría original `Anuncios`, procedimiento `Procedimiento Genérico`, expediente `493/2024`, publicado `2025-01-08`. [Documento](https://torrejoncillo.sedelectronica.es/preview-document/0646baf4-fb6a-42f2-9b25-bf65b44d6879).
- Ninguno de los registros mostraba fecha de fin. Las vistas previas contienen PDF oficiales y se pudieron recuperar con la sesión pública de la sede; no se añadieron fechas que no publicara el tablón.
- Se revisó el [Portal de transparencia](https://torrejoncillo.sedelectronica.es/transparency), incluida su sección de urbanismo, obras públicas y medioambiente. Es un índice de transparencia/documentos, no otro tablón ni un archivo de anuncios. El tablón visible no enlaza un histórico o archivo público. Por ello, el alcance verificado es el tablón de anuncios accesible; no se afirma cobertura de un archivo que no está expuesto ahí.
- La portada de sede enlaza los boletines generales (BOE, DOE y BOP de Cáceres) y un perfil independiente de contratante. No se incorporan los boletines provinciales generales ni el servicio de contratación independiente: no son tablones municipales dedicados ni archivos municipales dedicados. No se considera que su omisión haga incompleta la captura del tablón.

## Planeamiento y otras fuentes

- Se consultaron la portada del [portal web municipal](https://www.torrejoncillo.es/), el tablón y el apartado de transparencia de urbanismo. No se verificó un inventario municipal actualizado ni un feed público dedicado que permita capturar con fiabilidad los expedientes de planeamiento; por eso `proyectos.enabled: false`.
- Hay publicaciones urbanísticas oficiales aisladas, como el [anuncio DOE sobre la aprobación provisional de la modificación puntual n.º 9 del Plan General Municipal](https://doe.juntaex.es/otrosFormatos/html.php?anio=2026&doe=1170o&xml=2026081000). Es una publicación en un boletín general, no un feed municipal de proyectos. Se deja como enlace útil y no se confunde con el tablón ni con un inventario de proyectos.
- `licencias.enabled: false`: no se verificó un registro público fiable de licencias concedidas. `schedule.enabled: false`; `geocode.jitter_missing: false`.

## Validación y evidencia

- `python -m unittest municipio.test_torrejoncillo`: 1 test correcto. El test usa respuestas deterministas del lector compartido y comprueba la inclusión de un aviso de empleo (no urbanismo), el seguimiento de una segunda página, la fecha publicada y la categoría original.
- Captura en vivo con `municipio.anuncios_runner.update` y `manifest._output_dir = evidence/`: `status: ok`, 2 filas, 0 clics, `truncated: false`, 2 clases `pendiente`.
- Evidencia preservada en `evidence/`: HTML del tablón y de transparencia, vistas previas oficiales de los dos documentos, PDF de cada aviso, `anuncios.jsonl` y `anuncios_state.json`.
