# Formentera del Segura — INE 03070

Verificación y captura en vivo: 2026-12-07.

## Tablón municipal y cobertura

- [Web oficial del Ayuntamiento](https://www.formenteradelsegura.es/) enlaza el
  [Tablón de Anuncios](https://formenteradelsegura.sedelectronica.es/board), que
  es el tablón de la sede electrónica municipal Gestiona.
- Fuente configurada: `https://formenteradelsegura.sedelectronica.es/board/`.
  Respuesta pública HTTP 200; el lector compartido Gestiona recorrió la página
  inicial y no necesitó llamadas «Mostrar más» (18 avisos, 0 clics, sin
  truncamiento). El tablón mostrado no expone una página adicional ni un enlace
  de archivo/histórico. La sede también enlaza el tablón desde Inicio y desde el
  Portal de Transparencia; no se encontró un segundo tablón municipal.
- El Portal de Transparencia
  (`https://formenteradelsegura.sedelectronica.es/transparency`) es una sección
  distinta de divulgación documental por materias (incluye urbanismo y enlaza
  anuncios individuales), no un archivo exhaustivo del tablón. No se mezcló con
  los avisos activos para evitar duplicados/documentación que no sea publicación
  del tablón.
- La web municipal expone Urbanismo, Obras, Trámites urbanísticos, Ley urbanística
  valenciana y PATRICOVA. Revisadas las páginas
  `https://www.formenteradelsegura.es/areas-de-trabajo/urbanismo/`,
  `/areas-de-trabajo/urbanismo/obras/` y
  `/areas-de-trabajo/urbanismo/tramites-urbanisticos/`: son páginas informativas
  o de trámites, sin un inventario completo de actuaciones/proyectos con registros
  individualizados. No se verificó un feed de planeamiento independiente, por lo
  que `proyectos.enabled` permanece desactivado; las publicaciones urbanísticas
  del tablón sí se capturan como anuncios.
- El Boletín Oficial de la Provincia de Alicante publica anuncios municipales,
  pero es el boletín provincial general, no un espejo dedicado exclusivamente a
  Formentera del Segura. Se mantiene fuera de esta captura. El perfil del
  contratante y los servicios generales de contratación también son fuentes
  independientes y no sustituyen publicaciones del tablón municipal.

## Resultado y metadatos

La captura incluyó **18 avisos** de todas las materias que presenta el tablón:
13 con categoría original «Anuncios», 2 «Urbanismo», 1 «Ordenanzas y
reglamentos», 1 «Ayudas y Subvenciones» y 1 «Empleo Público». Procedimientos
originales disponibles: Selecciones de Personal y Provisiones de Puestos (6),
Concesión de Subvenciones (3), Contrataciones (2), Procedimiento Genérico (2),
Subvenciones Solicitadas a Otra Administración (2), Disposiciones Normativas,
Planificación y Ordenación de Personal y Otros (1 cada uno). Se conservaron los
títulos, descripciones, expediente y enlaces `preview-document` que ofrece
Gestiona. 17 avisos muestran fecha de publicación explícita, entre 2026-04-30 y
2026-11-27; uno no aporta fecha. No se dedujeron fechas ni categorías. Los 18
registros quedan `clase: pendiente` para clasificación posterior.

El listado no presentó una paginación activa, y la lectura completa se confirmó
por terminación normal del lector, no por una lista vacía. La evidencia local
solicitada está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`;
el estado indica `complete: true`, `rows: 18`, `clicks: 0`.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
  -m unittest municipio.test_formentera_del_segura -v`: 2 tests correctos. Cubren
  un aviso no urbanístico con categoría/fecha originales y una segunda página
  simulada recorrida por el lector compartido Gestiona.
- Captura en vivo mediante `municipio.anuncios_runner.update` con
  `manifest._output_dir` establecido en el directorio `evidence/`: `status: ok`,
  18 filas, 0 clics, `truncated: false`.
