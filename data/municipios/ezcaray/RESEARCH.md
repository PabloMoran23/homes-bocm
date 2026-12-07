# Investigación de Ezcaray (INE 26061)

## Fuentes de anuncios

- Tablón oficial: https://ezcaray.sedelectronica.es/board/ — listado general de anuncios de la sede Gestiona. Se configura el lector compartido (`anuncios.enabled: true`); no hay filtros por materia, categoría o fecha.
- Inicio de la sede: https://ezcaray.sedelectronica.es/info.0 — identifica el Tablón de anuncios y muestra avisos recientes. Su bloque visible es una selección/enlace al tablón, no un listado adicional.
- Web municipal: https://www.ezcaray.org/ — anuncia noticias municipales y enlaza la sede. No se encontró un segundo archivo oficial de anuncios municipales separado del tablón.
- La sede ofrece enlaces a Perfil de contratante y Transparencia. Son servicios distintos, no otro tablón general. La contratación independiente no se incorpora al conjunto de anuncios. El Boletín Oficial de La Rioja (https://web.larioja.org/bor-portada) es el boletín provincial general, sin un archivo dedicado exclusivamente a publicaciones de Ezcaray; queda fuera del alcance de este tablón.

La respuesta pública de `/board/` fue HTTP 200 y expuso cinco filas. No contiene control «Mostrar más», enlace de archivo/histórico ni señal de más páginas. La lectura compartida terminó sin truncamiento (0 clics; 1 página inicial); se capturaron todas las filas visibles. No hay un archivo histórico del tablón ofrecido en la página, por lo que la captura cubre el listado actualmente publicado, no anuncios retirados. La sede puede mostrar avisos generales y de muchas materias; se conserva el listado completo.

## Captura local

Se ejecutó `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`. Resultado: `status=ok`, 5 avisos, `clicks=0`, `truncated=false`, estado completo. Evidencia conservada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

Campos recuperados de los cinco avisos: URL oficial de vista previa, título, fecha de publicación, expediente, categoría, procedimiento y descripción. No se publicaba fecha de fin en las filas. Fechas explícitas (ISO): 2026-12-03, 2026-11-10, 2026-11-09, 2026-04-20 y 2026-02-24. La captura incluye, entre otros, el aviso no urbanístico «Número de electores noviembre 2026 Ezcaray» (categoría «Anuncios», procedimiento «Procedimiento Genérico»), además de presupuesto, urbanismo, horario de bares y calendario fiscal. Cada aviso conserva su UUID de documento en el enlace y su ID estable `gestiona-…`.

## Planeamiento / proyectos

- Página oficial: https://www.ezcaray.org/gestion-municipal-normas-subsidiarias-de-planeamiento/.
- La página afirma que el Plan General Municipal está en fase de tramitación y publica la normativa urbanística vigente, documentos de Normas Subsidiarias y planimetría. El adaptador registra el PGM como proyecto municipal en tramitación, sin fechas ni geometría, ya que la página no documenta esos datos. Los enlaces de normativa y planos son material de planeamiento, no expedientes individuales.
- No se identificó un feed verificable de licencias concedidas; `licencias.enabled: false`. `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_ezcaray` ejecutó 3 pruebas con éxito. Las pruebas verifican un aviso no urbanístico, fechas y expediente parseados, y paginación del lector Gestiona con una segunda página simulada.
