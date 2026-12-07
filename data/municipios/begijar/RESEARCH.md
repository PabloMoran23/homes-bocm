# Begíjar — INE 23014

Verificación en vivo: 2026-12-06. La captura de anuncios se realiza con el
lector compartido de Gestiona; la planificación se mantiene como salida
independiente.

## Fuentes oficiales consultadas

- Tablón de anuncios de la Sede Electrónica de Begíjar:
  https://begijar.sedelectronica.es/board/ — HTTP 200. La portada municipal
  enlaza este tablón como «Tablón de Edictos» y la sede identifica el sitio como
  Sede Electrónica de Begíjar. La consulta pública muestra filas y un control
  «Mostrar más» de Gestiona.
- Ayuntamiento de Begíjar: https://www.begijar.es/ — HTTP 200. Confirma los
  accesos a la sede y al tablón; también enlaza el Perfil del Contratante
  externo. La web no presenta otro tablón o archivo de anuncios.
- Inventario de desarrollo urbanístico de Diputación Provincial de Jaén:
  https://www.dipujaen.es/export/sites/default/galerias/galeriaDescargas/diputacion/dipujaen/infraestructuras-municipales/Urbanismo/documentacion/DESARROLLO-ACTUAL_JUNIO-25.pdf
  — HTTP 200, PDF oficial de planeamiento municipal, con Begíjar (código 014),
  su figura general «NN.SS. (Revisión)» y su tabla de expedientes de planeamiento.
  Se conserva la figura general como registro separado de proyectos; este PDF
  no proporciona geometría GIS.
- La Sede incluye accesos a transparencia y al Perfil del Contratante, pero no
  los publica como un segundo tablón municipal. El perfil apunta a una
  plataforma de contratación separada, fuera de esta captura.
- El BOP de Jaén es un boletín provincial general, no un espejo municipal
  dedicado. No se usa como feed de anuncios de Begíjar; resulta útil para
  localizar publicaciones provinciales, por ejemplo:
  https://bop.dipujaen.es/ — BOP Digit@l.
- Junta de Andalucía publica normativa y planeamiento en BOJA y ofrece su
  información de planeamiento en SITUA/VITUA. No se encontró una edición o
  archivo del BOJA dedicado exclusivamente a Begíjar que sustituya al tablón:
  https://www.juntadeandalucia.es/organismos/viviendajuventudyordenaciondelterritorio/areas/urbanismo/situa.html

## Captura de anuncios

Fuente configurada: `https://begijar.sedelectronica.es/board/`. El lector
El adapter delega la paginación al lector Gestiona compartido y visita la vista
previa oficial de cada aviso para recuperar el enlace directo `/preview/pdf/`
cuando está expuesto. Recorrió la primera página y un clic «Mostrar más»; se
visitaron dos páginas de resultados y el resultado vivo produjo 17 avisos únicos
con `truncated=false` (lectura completa según el paginador). Los 17 avisos
incluyeron una URL directa de PDF. No se filtra por tema, categoría, fecha ni
expediente.
Incluye, entre otros, subvenciones, padrones fiscales, normativa, órganos de
gobierno y notificaciones.

Los datos visibles incluyen ID de documento, título, expediente, procedimiento,
categoría, descripción, fecha de publicación y enlace de vista previa cuando
la sede los ofrece. Las fechas son fechas documentadas por el tablón y se
normalizan a `YYYY-MM-DD`; no se infieren fechas de captura como publicación.
Las 17 filas aportaron título, expediente, procedimiento, categoría, descripción,
fecha de publicación y URL; ninguna mostró fecha de fin. Las fechas explícitas
abarcan 2025-01-03 a 2026-12-04. Categorías originales: Anuncios (12), Ayudas y
Subvenciones (3), Ordenanzas y reglamentos (1), Órganos de gobierno (1). La
vista previa oficial se conserva como `url`; el PDF se añade a `adjuntos` como
URL oficial independiente. Si falla una página de vista previa, se conserva el
aviso y se informa la lectura como truncada.

La portada consultada solo muestra avisos en exposición y no ofrece enlace a un
archivo histórico o a otro tablón oficial municipal. Por tanto, la lectura
completa cubre el listado público que ofrece el tablón actual, no avisos ya
retirados. La sede puede contener trámites históricos y el BOP publica edictos
municipales, pero no se halló un archivo dedicado de avisos del tablón. El
resultado no debe considerarse cobertura de la contratación independiente ni
del BOP general.

## Planeamiento, licencias y alcance

El registro oficial de urbanismo de Diputación de Jaén incluye el municipio y
declara como figura general «NN.SS. (Revisión)». Se usa esa ficha en la salida
normal de proyectos, separada del tablón. No se asigna fecha a la ficha: las
fechas cercanas a la cabecera carecen de etiquetas semánticas inequívocas en la
extracción de texto. No se verificaron geometrías ni un feed fiable de licencias
concedidas. Por eso `licencias.enabled=false`, no se genera jitter, y la
programación está desactivada.

## Evidencia y validación

- `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a
  `evidence/`: captura local `anuncios.jsonl` + `anuncios_state.json`; 17 filas,
  un clic, completa y 17 URLs directas de PDF.
- Extracción en vivo del PDF de Diputación mediante el adapter: 1 ficha de
  figura general en `evidence/proyectos.jsonl`; sin fecha inferida ni geometría.
- Tests: `python -m unittest municipio.test_begijar` con la ruta de Python
  indicada en el encargo. Incluyen una notificación no urbanística y una
  respuesta paginada del lector compartido.
