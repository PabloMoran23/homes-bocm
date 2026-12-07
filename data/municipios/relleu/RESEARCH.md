# Relleu — INE 03112

Verificación y captura pública: 6 de diciembre de 2026. La lectura del tablón
oficial produjo tres anuncios y el estado del lector fue completo.

## Anuncios oficiales

- Tablón de anuncios Gestiona: <https://relleu.sedelectronica.es/board/>. HTTP
  200, una página con tres filas, sin control de continuación visible en esa
  respuesta; el lector compartido terminó con `clicks: 0`, `truncated: false`.
  Se conserva este listado completo, sin filtro temático.
- Se abrió públicamente el selector de listado de la sede. Su opción seleccionada
  es «Todos»; las otras opciones son Anuncios, Ayudas y Subvenciones, Bandos,
  Empleo Público, Ordenanzas y reglamentos, Órganos de gobierno, Presupuesto y
  Urbanismo. Son filtros del mismo tablón, no archivos independientes. La
  captura usa «Todos», no itera ni filtra por esas categorías.
- Inicio de la sede: <https://relleu.sedelectronica.es/info.0>. HTTP 200. Presenta
  una vista resumida de los mismos anuncios y un control «Más publicaciones»;
  no es un segundo tablón ni un archivo. El listado dedicado `/board/` ya entrega
  los tres registros con todos sus campos.
- La web municipal enlaza el mismo tablón en
  <https://www.relleu.es/planeamiento-urbanistico/> y en otras páginas. No se
  encontró una réplica municipal adicional ni un archivo histórico público en la
  navegación/listado inspeccionados. El selector no expone una opción de archivo.
  La lista vigente puede cambiar; por tanto,
  la captura completa se refiere a lo que publica el tablón al momento de lectura.
- La ruta oficial `/normative` muestra normativa general y enlaces legislativos,
  no edictos ni un boletín municipal. No se considera otra lista de anuncios.
  Algunas filas mencionan el BOP de Alicante; el BOP general es un feed provincial
  independiente y queda fuera de esta captura. No se encontró un archivo de
  edictos de Relleu dedicado dentro del BOP.

### Captura observada

| Fecha de publicación | Expediente | Categoría | Procedimiento | Título/documento |
| --- | --- | --- | --- | --- |
| 2026-10-30 | 554/2026 | Presupuesto | Modificaciones Presupuestarias | Edicto de aprobación definitiva de modificación presupuestaria n.º 8 de 2026 |
| 2026-10-30 | 555/2026 | Presupuesto | Modificaciones Presupuestarias | Edicto de aprobación definitiva de modificación presupuestaria n.º 9 de 2026 |
| 2025-12-09 | 553/2025 | Anuncios | Selecciones de Personal y Provisiones de Puestos | Convocatoria y bases de proceso selectivo de una plaza de limpiadora de edificios e instalaciones municipales |

Cada fila tiene URL oficial de `preview-document` con UUID estable. La sede no
publicó fecha final de exposición en las filas observadas. No se añadieron fechas
deducidas ni se capturaron como fuente los anuncios generales del boletín
provincial o del perfil/plataforma de contratación.

## Planeamiento, licencias y alcance

<https://www.relleu.es/planeamiento-urbanistico/> responde HTTP 200 y ofrece
documentación estática del planeamiento general: memoria, normas, ordenanza y
planos en PDF. Es útil como referencia urbanística, pero no presenta inventario
actualizable de expedientes de planeamiento, modificaciones o proyectos. Por
eso `proyectos.enabled` queda en `false`; no se transforma el juego de documentos
del plan en proyectos ni se inventan fechas o geometrías. No se verificó un
registro público de licencias concedidas, así que `licencias.enabled` también
queda en `false`.

## Implementación y evidencia

La sede es Gestiona (`*.sedelectronica.es`), por lo que `anuncios.enabled: true`
y `anuncios.board_url` apuntan al tablón oficial y el lector compartido conserva
categoría, procedimiento y expediente originales. Los registros quedan
`pendiente` para clasificación posterior.

Pruebas deterministas: `python -m unittest municipio.test_relleu` — 2 pruebas
correctas. Cubren un aviso de empleo (no urbanismo), conservación de metadatos,
paginación de dos páginas y deduplicación. La captura local solicitada se ejecutó
con `municipio.anuncios_runner.update` y `manifest._output_dir` apuntando a
`evidence/`:

- `evidence/anuncios.jsonl`: tres anuncios públicos.
- `evidence/anuncios_state.json`: `complete: true`, `rows: 3`, `clicks: 0`.

La captura fue solo de lectura pública. La página/dataset accesible está completo
según el control de paginación observado, aunque no hay archivo histórico
municipal descubierto en las páginas revisadas.
