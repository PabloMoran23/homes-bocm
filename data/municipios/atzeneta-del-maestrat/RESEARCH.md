# Atzeneta del Maestrat — INE 12001

Investigación y captura: 6 de diciembre de 2026. Captura local escrita en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`.

## Fuentes de avisos

- Tablón electrónico oficial Gestiona: <https://atzenetadelmaestrat.sedelectronica.es/board/>. Consultado con el lector compartido `municipio.gestiona_board.read_board`; la página inicial usa la acción Ajax de “Mostrar más”, no `?page=N`.
- Lista oficial municipal “Bandos”: <https://www.atzenetadelmaestrat.es/es/bandos>. Se siguió cada aviso enlazado desde la lista; el artículo actual es <https://www.atzenetadelmaestrat.es/es/bandos/autorizacion-quemas-agricolas-2026-2027>, con los adjuntos [DOC](https://www.atzenetadelmaestrat.es/sites/L01120017/files/2026-10/Autorizaci%C3%B3n%20quemas%20Atzeneta%2026-27_0.doc) y [PDF](https://www.atzenetadelmaestrat.es/sites/L01120017/files/2026-10/Autorizaci%C3%B3n%20quemas%20Atzeneta%2026-27_0.pdf). La lista observada tiene un artículo y no muestra paginación ni archivo adicional. La fecha de publicación no aparece como metadato explícito en el artículo, por lo que queda vacía.

La captura devuelve la unión deduplicada de ambas fuentes con ID estable por sede/documento. El lector recorrió 10 páginas del tablón (página inicial y 9 respuestas Ajax) y visitó la lista y el artículo de Bandos: 12 páginas/documentos en total, 94 avisos Gestiona y 1 aviso de Bandos, 95 registros únicos. Resultado de `update`: `status=ok`, `truncated=false`, estado `complete=true`, 11 solicitudes/clics contabilizados por los dos lectores. No se alcanzó el tope de páginas ni hubo fallos.

Todos los 94 registros Gestiona conservaron su expediente, procedimiento, descripción, categoría y fecha de publicación explícitos. Las categorías de origen fueron Órganos de gobierno (60), Ordenanzas y reglamentos (21), Anuncios (10) y Presupuesto (3). Se documentaron 94 fechas de publicación, desde `2014-11-12` hasta `2026-12-04`; no había fechas de fin. El aviso web de Bandos añade título, URL, descripción y adjuntos; no se le inventó una categoría, expediente, procedimiento o fecha. La clase queda `pendiente` para los 95 avisos.

El BOP general de Castellón y los portales generales de contratación no se mezclan en la captura: no son tablones municipales ni archivos municipales dedicados. La web municipal tiene además Noticias (<https://www.atzenetadelmaestrat.es/es/noticias-0>), que es una cronología de noticias/eventos, no un listado de avisos oficiales; queda fuera.

## Planeamiento y licencias

Se verificó la publicación municipal del [PGOU aprobado definitivamente en 2022](https://www.atzenetadelmaestrat.es/sites/L01120017/files/2022-12/Publicaci%C3%B3n%20BOP%20aprobaci%C3%B3n%20definitiva%20PGOU.pdf) y un anuncio puntual del [PAI de la UE-7 en el DOGV](https://www.atzenetadelmaestrat.es/sites/L01120017/files/2024-02/Anunci%20PAI%20UE%207%20Atzeneta%20del%20Maestrat.pdf). Son documentos publicados, pero no se halló un inventario o feed municipal vigente que permita seguimiento fiable de proyectos/planeamiento; por eso `proyectos.enabled=false`. No se verificó un registro público de licencias concedidas; `licencias.enabled=false`. `schedule.enabled=false` porque no se encontró programación municipal fiable. La geocodificación de datos sin coordenadas está desactivada (`jitter_missing=false`).

## Verificación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_atzeneta_del_maestrat -v`: 4 tests correctos. Cubren la retención de un aviso de empleo no urbanístico, dos páginas Ajax del lector, la lista Bandos con adjunto y la delegación del adaptador.
