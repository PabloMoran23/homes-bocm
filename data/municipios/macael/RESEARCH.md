# Macael — INE 04062

Investigación y captura local: 7 de diciembre de 2026.

## Tablón oficial y cobertura

La sede electrónica actual identifica el tablón público en
<https://macael.sedelectronica.es/board/>. El aviso municipal sobre el cambio
de ubicación indica que el tablón oficial debe consultarse en esa sede:
<https://macael.es/Servicios/cmsdipro/index.nsf/noticias.xsp?documentId=942359E05CF7B04BC12587C8003E36BE&p=Macael>.
Se utiliza `municipio.gestiona_board.read_board`, que obtiene las filas y sigue
la paginación Wicket «Mostrar más» sin filtrar categorías ni temas. La captura
conserva los IDs Gestiona basados en la sede y el ID del documento.

También se localizó el tablón municipal legado alojado en el portal de la
Diputación: <https://macael.es/Servicios/cmsdipro/index.nsf/tablon_view.xsp?p=Macael>.
Este ofrece categorías (incluidas empleo, normas, contratación, subvenciones y
planes) y un enlace «Histórico». Sin embargo, la página municipal informa que
el tablón oficial cambió de ubicación. En la comprobación directa el portal
legado respondió con una página de rechazo del servidor («La URL solicitada fue
rechazada»), por lo que no se pudo descargar ni verificar su histórico. El
adaptador consulta el tablón Gestiona completo y devuelve `truncated: true`
para mantener visible este hueco del archivo legado; no interpreta el rechazo
como tablón vacío. Las publicaciones actuales del tablón electrónico sí se
recuperan.

## Evidencia de captura

Captura real mediante `municipio.anuncios_runner.update` con
`manifest._output_dir` apuntando a `evidence/`:

- 18 avisos recuperados del tablón Gestiona actual; 1 clic Wicket de «Mostrar
  más» (dos páginas/listados servidos).
- Categorías originales: 16 `Anuncios`, 1 `Empleo Público`, 1 `Ordenanzas y
  reglamentos`.
- Fechas de publicación expresas: entre `2023-10-16` y `2026-12-06`; los 18
  registros recuperados muestran una fecha de publicación.
- Se conservan título, URL pública de vista previa del documento, expediente,
  procedimiento, categoría, descripción y fecha cuando aparecen en la fila.
  El tablón no ofrece adjuntos separados en las filas consultadas.
- `evidence/anuncios.jsonl` conserva las 18 filas y
  `evidence/anuncios_state.json` registra `complete: false` por el histórico
  legado no accesible. Captura marcada como pendiente de clasificación.

Las categorías y materias variadas se capturan todas. Las categorías internas
del selector Gestiona no se usan como filtro.

## Otras fuentes oficiales y límites de alcance

- La web municipal conserva una página informativa del PGOU con documentos
  históricos y aprobación inicial de 2012:
  <https://macael.es/Servicios/cmsdipro/index.nsf/informacion.xsp?documentId=263404F993DC461DC1257A31003C3464&p=Macael>.
  No se verificó un inventario actual y fiable de proyectos urbanísticos, por
  eso `proyectos.enabled: false`. Los anuncios urbanísticos publicados siguen
  incluidos en la captura general del tablón.
- El portal municipal enlaza el Boletín Oficial de la Provincia de Almería y el
  perfil de contratante. Son flujos generales e independientes, no un tablón o
  archivo municipal dedicado; no se incorporan a esta captura. Enlaces:
  <https://www.dipalme.org/Servicios/cmsdipro/index.nsf/tablon_view_entidad.xsp?p=SedeMacael>
  y <https://www.macael.es/Servicios/cmsdipro/index.nsf/tablon_view_perfil.xsp?p=Macael>.
- No se verificó un registro público y completo de licencias concedidas.
  Licencias y calendario quedan desactivados; las coordenadas ausentes no se
  alteran (`geocode.jitter_missing: false`).

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_macael`
ejecutó correctamente tres pruebas: aviso de empleo no urbanístico con
metadatos, lectura de varias páginas y delegación al lector Gestiona con marca
de cobertura parcial del archivo legado.
