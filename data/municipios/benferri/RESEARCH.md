# Benferri — INE 03025

Verificación en vivo: 2026-12-06. Captura pública, de solo lectura. El tablón
Gestiona respondió y la extracción de anuncios terminó completa; el feed de
proyectos se ejecutó por separado. No se asignaron clases editoriales.

## Anuncios oficiales

- [Tablón de anuncios de la sede electrónica](https://benferri.sedelectronica.es/board/)
  — fuente principal oficial Gestiona. HTTP 200; una página, 9 avisos, 0 clics
  de paginación, `truncated: false`. `anuncios_state.json` informa
  `complete: true`.
- [Página municipal del Tablón de anuncios](https://www.benferri.es/httpbenferri-sedelectronica-esinfo-0/tablon-de-anuncios/)
  — espejo/enlace municipal al mismo tablón de la sede. No se encontró un
  archivo histórico distinto ni una página pública adicional de resultados.
- [Portada municipal](https://www.benferri.es/) — enlaza el tablón oficial de la
  sede y el espejo anterior.

La captura produjo 9 registros con IDs Gestiona estables y títulos, expediente,
categoría, procedimiento, descripción y URL oficial de previsualización. El
tablón documentó fecha de publicación en los 9 registros; no expuso fecha de fin.
Fechas y cantidades: 2026-11-03 (1), 2026-11-02 (4), 2026-10-02 (1),
2025-11-07 (1), 2025-07-02 (1) y 2024-06-11 (1). Categorías originales: empleo
público (2), presupuesto (1) y ordenanzas y reglamentos (6). Los procedimientos
originales también se conservaron. La cobertura incluye avisos no urbanísticos,
como empleo público y planificación presupuestaria. La página actual no expuso
botón de paginación ni archivo; no se consultaron fechas ni filtros para recortar
el tablón.

Las URLs de cada anuncio apuntan al documento oficial de previsualización
publicado en el tablón. Estas páginas pueden contener el visor del documento;
el lector compartido conserva la URL oficial enlazada desde cada fila.

La sede también enlaza el [portal de transparencia](https://benferri.sedelectronica.es/transparency/)
y el [perfil del contratante](https://benferri.sedelectronica.es/contractor-profile-list).
El primero presenta categorías documentales generales, incluida urbanismo, pero
no una segunda lista de anuncios. El segundo es el servicio separado de
contratación, no un tablón municipal; no forma parte de esta captura. No se
encontró un boletín o archivo dedicado de Benferri alojado por la Diputación. El
BOP general y los servicios separados de contratación quedan fuera del alcance.

## Proyectos y planeamiento

- [Registro municipal de Programas y AIU](https://www.benferri.es/registro-de-programas-y-aiu/)
  y su [ficha del Plan Parcial Altos del Pino](https://www.benferri.es/agrupacion-de-interes-urbanistico-plan-parcial-altos-del-pino/)
  son el inventario municipal oficial verificado. La ficha publica el registro
  01/2024 y fecha de inscripción 2024-06-17. La extracción separada produjo un
  proyecto; no mezcla estos datos con los anuncios.
- [Normas urbanísticas municipales](https://www.benferri.es/ayuntamiento/normas-urbanisticas/)
  ofrece normativa de planeamiento, no otro registro vigente de proyectos.

No se encontró geometría asociada de forma verificable al Plan Parcial Altos del
Pino. El proyecto conserva `lat`, `lon` y `geometry` vacíos y
`publication_ready: false`. La cobertura de proyectos es el registro municipal
de Programas y AIU; no representa todos los instrumentos históricos de
planeamiento ni un registro de licencias concedidas. Por ello, licencias y
programación están deshabilitadas y no se aplica jitter a ubicaciones ausentes.

## Validación y evidencia

- `python -m unittest municipio.test_benferri`: 3 pruebas correctas. Incluye una
  prueba del lector compartido con dos páginas y un aviso no urbanístico, además
  de validaciones del feed de proyectos.
- `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a
  `evidence/`: 9 anuncios, estado completo, 0 clics, 9 clases `pendiente`.
- `BenferriAyuntamientoAdapter.backfill_proyectos` en vivo: 1 proyecto,
  publicación no lista por falta de geometría verificada.
- Evidencia local: `evidence/anuncios.jsonl`, `evidence/anuncios_state.json` y
  `evidence/proyectos.jsonl`.
