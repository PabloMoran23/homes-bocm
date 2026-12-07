# Madrigalejo: fuentes y cobertura

Revisión de fuentes y captura en vivo: 2026-12-06. Código INE `10112`, provincia de Cáceres, comunidad autónoma de Extremadura.

## Tablón municipal

- Fuente principal: [Tablón oficial de la Sede Electrónica de Madrigalejo](https://madrigalejo.sedelectronica.es/board/). Es una sede Gestiona. El manifest fija `anuncios.enabled: true` y esa URL; la lectura utiliza `municipio.gestiona_board.read_board` compartido.
- La lectura local visitó la portada del tablón y realizó una petición Wicket «Mostrar más»; consolidó 17 avisos únicos y terminó con `truncated: false` (`clicks: 1`, `complete: true`). El contenido inicial expuso 10; la página AJAX entregó los restantes. No se detectaron bucles ni errores.
- Se capturaron avisos de todas las materias presentes: 11 «Órganos de gobierno», 4 «Anuncios», 1 «Ordenanzas y reglamentos» y 1 «Presupuesto». Hay metadatos de expediente, procedimiento y descripción en los 17 registros. Todos tienen URL oficial de vista previa y los 17 conservan la categoría original. Se encontraron 14 fechas explícitas de publicación distintas, entre `2025-01-07` y `2026-12-03`; 3 avisos comparten fechas ya contadas.
- La página inicial de la sede enlaza al tablón y presenta avisos recientes; se considera una vista de acceso al mismo listado, no una fuente adicional. Revisé también el enlace «Archivo» del catálogo: lleva a «Solicitud de Consulta de Fondos del Archivo», un trámite y no un archivo de anuncios publicados. En la revisión del tablón no apareció un enlace separado a archivo histórico ni un segundo listado municipal. La captura cubre el tablón público accesible y no afirma cubrir avisos retirados que el portal ya no expone.
- Evidencia procesada por la captura: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Los IDs `gestiona-…` se derivan de la sede y del identificador de documento y resultan estables entre lecturas.

## Planeamiento

- Fuente oficial independiente: [Registro de Instrumentos de Planeamiento Urbanístico y Ordenación Territorial SITEX](https://sitex.juntaex.es/SITEX/ptofiguras/ripu), Junta de Extremadura. La búsqueda de entradas municipales en el registro condujo a fichas oficiales `viewsigcat`; la ficha de las Normas Subsidiarias vigentes es, por ejemplo, [SITEX 35214](https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/35214).
- La ejecución del adaptador leyó 1 página de registro y 8 fichas de figuras vigentes de Madrigalejo; emitió 8 registros. Cada uno conserva título, referencia y código SITEX, estado, fechas explícitas de registro/aprobación/publicación, boletín de publicación cuando figura y los enlaces a documentos que la ficha expone. En esta revisión las fichas no presentaron enlaces de documentos en la tabla de recursos. La salida de comprobación local fue `/tmp/madrigalejo-proyectos.jsonl` (8 filas).
- Es un inventario oficial de instrumentos vigentes, no un registro de licencias ni una fuente de geometría de parcelas. Las fechas se copian de los campos explícitos de SITEX. No se infieren coordenadas. `proyectos.enabled` queda activado porque existe este feed fiable.

## Límites y enlaces relacionados

- No se ha configurado una captura del BOP de Cáceres general ni de servicios de contratación independientes: no son tablones municipales dedicados. La sede enlaza a publicaciones oficiales, entre ellas el [BOP de Cáceres](https://bop.dip-caceres.es) y el [Diario Oficial de Extremadura](https://doe.juntaex.es); sirven para consultar publicaciones oficiales y las aprobaciones de planeamiento, pero no se incorporan como feeds generales a la captura municipal de anuncios.
- No se ha localizado un registro público y fiable de licencias concedidas; `licencias.enabled: false`. `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Validación

- `python -m unittest municipio.test_madrigalejo`: 3 pruebas correctas. Incluye una categoría no urbanística, paginación con 2 páginas y el parser del registro SITEX.
- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` en `evidence/`: `status: ok`, 17 filas, 1 petición de paginación, `truncated: false`.
