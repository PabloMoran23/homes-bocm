# El Carpio de Tajo — fuentes y cobertura

## Tablón municipal

- Fuente oficial configurada: [Tablón de anuncios de la sede electrónica](https://carpio.sedelectronica.es/board/).
- Plataforma: Gestiona (`carpio.sedelectronica.es`); se usa el lector compartido `municipio.gestiona_board` sin filtros por tema, categoría o fecha.
- Captura local en `evidence/` el 2026-12-06: una página inicial consultada, cero clics de paginación, cuatro avisos y `truncated=false` / `complete=true`. La respuesta mostró cuatro filas y no ofreció control «Más publicaciones» ni paginador. Es una lectura completa de las filas que el tablón expuso en esa consulta.
- Fechas de publicación expresas: 2026-12-04 (dos documentos del expediente 379/2026), 2026-11-24 (expediente 141/2026) y 2025-06-05 (expediente 188/2025). No había fechas de fin.
- Metadatos de las cuatro filas:
  - `BOPVA-A-2026-03558`; categoría `Anuncios`; procedimiento `Cesiones de Bienes`; descripción `Licitación barra del centro cívico`; expediente `379/2026`.
  - `PLIEGO DE CONDICIONES ADMINISTRATIVAS CENTRO CIVICO`; categoría `Anuncios`; procedimiento `Cesiones de Bienes`; descripción `Licitación barra del centro cívico`; expediente `379/2026`.
  - `CARTEL PFEA 2026 Carpio`; categoría `Anuncios`; procedimiento `Subvenciones Solicitadas a Otra Administración`; descripción `EMPLEO AGRARIO 2026`; expediente `141/2026`.
  - `BOCYL-D-05062025-41`; categoría `Empleo Público`; procedimiento `Procedimiento Genérico`; descripción `OFERTA PUBLICA EMPLEO 2025`; expediente `188/2025`.
- Cada fila expone su URL pública `https://carpio.sedelectronica.es/preview-document/<UUID>`. El título BOPVA/BOCYL se conserva tal como lo muestra el tablón. Todas las capturas quedan `pendiente` para clasificación posterior.

## Otras páginas oficiales revisadas

- [Normativa y Ordenanzas](https://elcarpiodetajo.es/ayuntamiento/normativa-y-ordenanzas/) enlaza el Plan de Ordenación Municipal al [repositorio de normativa urbanística del Colegio Oficial de Arquitectos de Toledo](http://www.coaatietoledo.org/normativaurbanisticajulio2005/#Normativa%20urbanistica%20octubre%202021%2FCARPIO%20DE%20TAJO%2C%20EL). Es el inventario oficial de planeamiento usado por el adaptador de proyectos. La página no documenta fecha de publicación ni aporta geometría.
- El menú de la sede titulado «Archivo» resuelve a `/dossier.1`, catálogo de trámites y solicitud de consulta de fondos de archivo; «Urbanismo y Vivienda» resuelve a `/dossier.2`, también catálogo de trámites. No son archivos de avisos publicados.
- Se revisó [Actualidad Municipal](https://elcarpiodetajo.es/actualidad-municipal/), incluidas sus páginas públicas 1, 2 y 3 (`?avia-element-paging=2` y `?avia-element-paging=3`). Es una cronología general de noticias y actividades municipales, con publicaciones de asuntos variados; no está identificada como tablón ni como archivo dedicado de avisos. Por ello no se presenta como feed de avisos ni se usa para declarar incompleto el tablón Gestiona.
- El [Boletín Oficial de la Provincia de Toledo](https://bop.diputoledo.es/) es un boletín provincial general, no un tablón municipal dedicado ni un archivo de ediciones municipal; queda fuera del alcance de esta captura. La sede enlaza aparte el perfil del contratante; no se mezcla una plataforma de contratación independiente con el tablón.
- La sede antigua `https://elcarpiodetajo.toledo.gob.es` no respondió durante la comprobación de red. La sede actualmente enlazada desde el directorio oficial y operativa es `https://carpio.sedelectronica.es/`; no se necesita la sede anterior para leer el tablón.

## Pruebas y estado

- `python -m unittest municipio.test_el_carpio_de_tajo`: 2 pruebas correctas. Incluye una categoría no urbanística y una respuesta simulada de dos páginas del lector Gestiona.
- Captura solicitada ejecutada mediante `municipio.anuncios_runner.update` con `manifest._output_dir` establecido en `evidence/`: `status=ok`, 4 avisos, 0 clics, `truncated=false`.
- `licencias.enabled=false`; no se verificó un registro público fiable de licencias concedidas. `schedule.enabled=false`; `geocode.jitter_missing=false`.
