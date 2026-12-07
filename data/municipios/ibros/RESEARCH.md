# Ibros (23046): investigación del tablón y feeds

## Fuentes oficiales consultadas

- Tablón municipal vigente: [https://ibros.sedelectronica.es/board/](https://ibros.sedelectronica.es/board/). Es el tablón de la Sede Electrónica de Ibros, alojada en Gestiona. `anuncios_runner.update` usa el lector compartido `municipio.gestiona_board.read_board`; el manifest fija `anuncios.enabled: true` y esa URL oficial.
- Inicio de la sede, que enlaza el mismo Tablón de anuncios: [https://ibros.sedelectronica.es/](https://ibros.sedelectronica.es/).
- Planeamiento provincial de Diputación de Jaén: [https://www.dipujaen.es/conoce-diputacion/areas-organismos-empresas/areaF/urbanismo/planeamiento/](https://www.dipujaen.es/conoce-diputacion/areas-organismos-empresas/areaF/urbanismo/planeamiento/). Ofrece enlaces al registro de planeamiento de la Junta y a un documento provincial de desarrollo del planeamiento, no un listado municipal de proyectos en curso.
- Publicación oficial del PGOU de Ibros en BOJA: [https://www.juntadeandalucia.es/boja/2007/72/15](https://www.juntadeandalucia.es/boja/2007/72/15). Es una referencia del plan aprobado, no un feed de novedades o actuaciones.
- La sede enlaza también el BOP de Jaén y el perfil del contratante. El BOP general y el servicio independiente de contratación no son tablones municipales y quedan fuera de esta captura. Cuando una publicación se expone en el tablón de Ibros, se captura allí.

## Captura en vivo

Ejecutada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` establecido en `evidence/`.

- Feed capturado: tablón oficial de Ibros en `https://ibros.sedelectronica.es/board/`.
- Páginas/estados de listado visitados: la página inicial y tres respuestas de paginación Wicket («Mostrar más»), cuatro estados de lista en total. El lector compartido mantiene la sesión y deduplica por ID estable.
- Resultado: 38 anuncios, 3 clics de paginación, `truncated: false`, `complete: true`. El tablón tenía filas en la página inicial y la paginación llegó a su fin sin errores.
- Cada aviso tiene URL absoluta al documento oficial `/preview-document/{UUID}`, título, UUID, expediente, descripción, categoría y procedimiento. Los 38 tienen fecha de publicación documentada (30 fechas distintas; intervalo 2026-01-08 a 2026-12-03); ninguno expone fecha de fin. Los 38 tienen descripción y expediente; hay 23 expedientes distintos. La sede ofrece la previsualización oficial del documento y su enlace de descarga aparece en la propia previsualización.
- Categorías originales: Anuncios 22, Ayudas y Subvenciones 8, Presupuesto 6, Empleo Público 1, Bandos 1.
- Procedimientos originales: Selecciones de Personal y Provisiones de Puestos 14, Subvenciones Solicitadas a Otra Administración 12, Modificaciones Presupuestarias 5, Procedimiento Genérico 3, Elaboración y Aprobación del Presupuesto 2, Padrón Fiscal 1, Licencias Urbanísticas 1.
- Los 38 registros quedan `clase: pendiente`, sin filtro por tema. No se asignaron fechas no documentadas.
- Evidencia local conservada: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Cobertura y límites

La portada y el menú de la sede dirigen a este mismo tablón. La página examinada no ofrece un filtro de archivo, un índice histórico ni un enlace a otro tablón municipal; el lector sí agotó todas las páginas accesibles del listado actual. No se halló un espejo oficial dedicado adicional alojado por la Diputación. Por tanto, la captura cubre todas las filas visibles en el tablón expuesto, pero no afirma recuperar anuncios históricos ya retirados.

La Diputación de Jaén publica referencias de planeamiento provincial y el BOJA contiene la publicación normativa del PGOU de Ibros, pero no se verificó un feed fiable de proyectos urbanísticos municipales en curso que pudiera alimentar el output normal de proyectos. Por ello `proyectos.enabled: false`. Tampoco se verificó un registro público de licencias (`licencias.enabled: false`); `schedule.enabled: false` y `geocode.jitter_missing: false`.
