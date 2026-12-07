# Val de San Vicente — INE 39095

Verificación en vivo: 2026-12-06. El tablero y el archivo municipal respondieron
sin autenticación. La captura de anuncios terminó con `complete: true`, 17 avisos
y cero páginas fallidas o truncadas.

## Fuentes oficiales de anuncios

- [Tablón de anuncios de la sede electrónica](https://aytovaldesanvicente.sedelectronica.es/board/)
  — Gestiona público. Se leyó con `municipio.gestiona_board.read_board`, el lector
  compartido, sin filtros por categoría o fecha. La lectura actual devolvió 8 filas
  y no necesitó clic AJAX de paginación. Conserva IDs de documento, expediente,
  título, categoría/procedimiento originales, fechas expresas y enlaces de vista.
- [Archivo municipal «Bandos y Anuncios»](https://www.aytovaldesanvicente.es/index.php/nuestro-municipio-2/bandos-y-anuncios)
  — archivo separado del tablón electrónico, con páginas de detalle y adjuntos.
  El listado vigente expuso 9 entradas en una página; se visitó el listado y los 9
  detalles. No había enlace de página siguiente en la respuesta revisada. Se
  siguieron enlaces de paginación `rel=next` o con `limitstart`/`start` cuando
  aparecen, con un máximo de 100 páginas y detección de ciclos. Un fallo de página
  deja el resultado marcado como truncado.

La unión del tablón y del archivo dio **17 registros**: 8 Gestiona y 9 del archivo
web. Los identificadores son estables por fuente y documento/URL. Se preserva la
procedencia concreta en `fuente_original`, además del campo de fuente general que
añade el runner. La captura en `evidence/anuncios.jsonl` registra los 17 anuncios
como `pendiente` para clasificación posterior. En los 17 se documenta fecha de
publicación, con rango observado **2024-05-18 a 2026-12-02**; el archivo aporta 9
enlaces a adjuntos oficiales. La sede aporta expedientes y categorías como
«Anuncios», «Órganos de gobierno», «Empleo Público», «Urbanismo» y «Presupuesto».
Los detalles del archivo conservan la categoría publicada «Bandos y anuncios».
No se rellena procedimiento, expediente o fecha que la fuente no indica.

Ejecución solicitada: `municipio.anuncios_runner.update` con
`manifest._output_dir` establecido en el directorio absoluto `evidence/`. Estado
guardado en `evidence/anuncios_state.json`: `rows: 17`, `complete: true`, URL del
tablón oficial. El contador `clicks: 10` del runner suma 9 páginas de detalle del
archivo y su página de listado; el lector Gestiona no requirió clic de paginación.

## Fuentes relacionadas y límites de alcance

El portal municipal enlaza además [Normativa urbanística](https://www.aytovaldesanvicente.es/index.php/nuestro-municipio-2/normativa-urbanistica),
[Contratación municipal](https://www.aytovaldesanvicente.es/index.php/nuestro-municipio-2/contratacion-municipal)
y [Bolsas de empleo](https://www.aytovaldesanvicente.es/index.php/nuestro-municipio-2/bolsas-de-empleo).
La página de normativa revisada contiene documentos estáticos y no un inventario
fiable de actuaciones de planeamiento; por eso `proyectos.enabled: false`. No se
afirma que el inventario de anuncios sustituya a una capa de proyectos. Licencias
concedidas y agenda de ejecución tampoco están verificadas, así que ambas están
desactivadas. No se inventan coordenadas y `geocode.jitter_missing` permanece en
`false`.

El [Boletín Oficial de Cantabria](https://boc.cantabria.es/) es un boletín general,
y el perfil de contratante es un servicio de contratación separado; quedan fuera
de esta captura municipal. Son referencias útiles para búsquedas independientes,
pero su ausencia aquí no supone que el tablón esté incompleto. La copia municipal
de los anuncios relacionados con BOC sí se incluye cuando aparece en cualquiera de
los dos listados capturados.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_val_de_san_vicente`
— 3 pruebas correctas. Cubren un aviso no urbanístico, fechas/adjuntos, ausencia
de fechas inferidas, unión de fuentes y paginación del archivo con deduplicación de
IDs. La paginación del archivo se prueba con páginas simuladas porque la lectura
en vivo encontró una sola página.
