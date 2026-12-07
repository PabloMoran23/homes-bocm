# Peraleda de la Mata: fuentes y captura

Revisado el **2026-12-06**. Código INE **10140**, provincia Cáceres, comunidad autónoma Extremadura.

## Anuncios oficiales

- [Tablón de anuncios de la sede electrónica (Gestiona)](https://peraledadelamata.sedelectronica.es/board/): fuente de anuncios vigentes. Se usa el lector compartido `municipio.gestiona_board.read_board` a través del adaptador. Lectura pública completada: **17 avisos**, primera página y **1** petición «Mostrar más»; `truncated=false`.
- [Archivo del Tablón de Anuncios municipal](https://www.peraledadelamata.es/tablon-de-anuncios): archivo municipal oficial independiente en la web del Ayuntamiento. La página expuso **100 fichas** en una lista y no mostró paginación ni control para cargar más. Se visitó la lista y cada una de sus 100 fichas; **100 registros** conservados. La fecha constaba en 99, entre **2014-04-24** y **2017-06-19**. Hay 99 enlaces de adjuntos y 23 registros con descripción textual útil; los restantes mantienen título, URL y fecha disponibles. No se asignó una categoría o procedimiento a las fichas web cuando la fuente no los mostraba.
- Captura en unión deduplicada: **117 anuncios** (17 de Gestiona y 100 del archivo web), todos marcados `pendiente` para clasificación posterior. Fechas de publicación disponibles: **116**; fin de exposición no se publica en las fichas capturadas. Gestiona proporciona categoría, procedimiento y expediente en los 17 registros. Un detalle del archivo no mostraba fecha. Las fichas web se identifican con el ID de activo estable; Gestiona conserva sus IDs documentales estables.
- Cobertura de páginas: **103 solicitudes de página** en la captura (2 respuestas del tablón Gestiona, 1 índice web y 100 páginas de detalle); no hubo errores ni señales de truncamiento. El estado local quedó con `complete: true`. Los adjuntos se registran como enlaces, sin descargar el contenido de cada documento.
- Evidencia local de la captura: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

El portal municipal enlaza a ambos tablones. El [BOP de Cáceres](https://bop.dip-caceres.es/) y la [Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/) son enlaces útiles para consulta, pero son fuentes generales/independientes y no se incorporan a esta captura municipal. No se reporta su omisión como cobertura incompleta.

## Planeamiento, licencias y calendario

- La [sección municipal de Urbanismo, Obras Públicas y Medioambiente](https://www.peraledadelamata.es/urbanismo) no ofrece un inventario o feed fiable de instrumentos de planeamiento; la página solo expone una referencia a estudios de impacto ambiental. Se configura `proyectos.enabled: false`. Los anuncios de planeamiento que publique cualquiera de los tablones anteriores sí entran en la captura general.
- No se verificó un registro público de licencias concedidas: `licencias.enabled: false`.
- No se verificó una fuente oficial de sesiones/calendario que permita configurar un feed: `schedule.enabled: false`.
- `geocode.jitter_missing: false`.

## Validación

Pruebas deterministas ejecutadas con el intérprete requerido:

```text
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_peraleda_de_la_mata
Ran 3 tests — OK
```

Las pruebas cubren una convocatoria plenaria (no urbanismo), metadatos/adjuntos y la paginación de más resultados tanto en Gestiona como en un archivo con más de una página. La captura en vivo se ejecutó mediante `municipio.anuncios_runner.update` con `manifest._output_dir` establecido en `evidence/`; devolvió `status: ok`, 117 filas y `truncated: false`.
