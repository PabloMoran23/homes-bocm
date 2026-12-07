# Biescas — INE 22059

## Fuentes oficiales comprobadas

- [Tablón de anuncios de la Sede Electrónica de Biescas](https://biescas.sedelectronica.es/board/): el acceso público respondió y el lector Gestiona recorrió la lista completa disponible. La página ofrece la lista vigente y su control «Mostrar más»; no presenta un enlace ni control de archivo histórico. No se encontró una réplica municipal del tablón en una sede de diputación.
- [Web oficial del Ayuntamiento](https://www.biescas.es/): enlaza directamente a la sede electrónica, al [PGOU](https://www.biescas.es/secretaria/urbanismo/plan-general-de-ordenacion-urbana/) y a la página [Biescas Informa](https://www.biescas.es/bando-movil/). Esta última la describe como canal de noticias, novedades y eventos y enlaza a Bando Móvil; no se identificó como tablón o boletín oficial ni como espejo del tablón, por lo que queda como enlace informativo y no se mezcla con la captura formal de anuncios.
- [Perfil de contratante](https://contrataciondelestado.es/wps/poc?uri=deeplink%3AperfilContratante&ubicacionOrganica=%2FkgxhTOjuZ8%3D): la web municipal lo enlaza como servicio de contratación. Es un servicio separado, no un tablón municipal ni un archivo oficial de edictos; se excluye de esta captura.
- El BOP de Huesca no se consulta como fuente general. Los anuncios municipales que la sede publica enlazando a documentos del BOP sí se capturan desde el tablón de Biescas.

## Captura de anuncios

La sede es Gestiona. Se activa el lector compartido con `anuncios.enabled: true` y `anuncios.board_url` fijado a la URL oficial. No se filtra por tema, categoría ni fecha. El 2026-12-06, `municipio.anuncios_runner.update` escribió en `evidence/` una captura de 30 anuncios: la primera respuesta y 3 respuestas paginadas de «Mostrar más» (4 páginas/respuestas en total), con `complete: true` (`truncated: false`). No hubo errores de página ni límite de lectura.

Los 30 avisos tienen título, URL pública de vista previa del documento, UUID documental, expediente, procedimiento, categoría, descripción y fecha de publicación explícita. Las fechas publicadas abarcan 2025-12-11 a 2026-12-03. La fuente no proporcionó fecha de fin para ninguno. Las categorías originales incluyen Anuncios (22), Órganos de gobierno (4), Ordenanzas y reglamentos (2), Urbanismo (1) y Empleo Público (1). Los procedimientos originales incluyen aprobación/modificación de ordenanzas fiscales (8), contrataciones patrimoniales (6), selección de personal (5), órganos colegiados (3), disposiciones normativas (2), convocatoria del Pleno (2), planificación de personal, presupuesto, licencias urbanísticas y condiciones de trabajo (1 cada uno). Se conservan estas etiquetas como datos fuente; la captura queda pendiente de clasificación.

El cuerpo de la sede enlaza cada documento por su vista previa. El lector conserva esa URL; no deriva fechas ni enlaces de adjuntos ausentes del listado. Los anuncios de convocatorias, nombramientos, ordenanzas, presupuesto, órganos colegiados, contratación patrimonial y urbanismo quedan incluidos sin selección temática. Las salidas de evidencia `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` corresponden a esta captura completa.

No se encontró un archivo histórico público separado en el tablón. Por ello, la cobertura es completa respecto de la lista vigente expuesta por Gestiona en esta lectura, pero no afirma recuperar avisos retirados anteriormente que la sede ya no muestre.

## Planeamiento y resto de la salida

La página municipal del [Plan General de Ordenación Urbana](https://www.biescas.es/secretaria/urbanismo/plan-general-de-ordenacion-urbana/) publica textos, fichas y planos en PDF, incluido un plan especial anexo de Saqués. Se conserva un registro de proyecto correspondiente al PGOU y sus documentos enlazados. La página no permite verificar geometría vectorial de proyectos ni aporta una fuente parcelaria de desarrollo; por tanto la salida tiene coordenadas nulas y `publication_ready: false`. Se deja `proyectos.enabled: true` porque sí existe este feed municipal verificable de planeamiento; no se presenta el PGOU como una lista de proyectos con geometría.

No se verificó un registro público fiable de licencias concedidas (`licencias.enabled: false`). No hay agenda validada (`schedule.enabled: false`) ni se fabrican coordenadas (`geocode.jitter_missing: false`).

## Validación reproducible

- `python -m unittest municipio.test_biescas` con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`: 4 pruebas pasaron. Incluyen un aviso de empleo no urbanístico, paginación con deduplicación, fechas explícitas y rechazo de una página de planeamiento sin documentos.
- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: `status=ok`, 30 filas, 3 clics y lectura completa.
- Captura local: `evidence/anuncios.jsonl`, `evidence/anuncios_state.json`.

El lector común tuvo que usar la opción de TLS configurada en el manifest porque el entorno de ejecución rechazó la cadena de certificados presentada por la sede con la validación TLS predeterminada. Se accedió a la misma URL HTTPS pública; no se usó autenticación ni se eludieron restricciones de acceso.
