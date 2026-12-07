# Rionansa — INE 39063

Verificación en vivo: 2026-12-07. Las fuentes oficiales consultadas respondieron
por HTTP y la captura municipal produjo 37 registros sin truncamiento. La
captura completa del runner está en `evidence/anuncios.jsonl` y
`evidence/anuncios_state.json`; las páginas HTML de referencia están en
`evidence/source_pages/`.

## Anuncios municipales

El manifest usa el lector compartido Gestiona mediante el adaptador municipal,
con `anuncios.enabled: true` y la URL oficial
`https://aytorionansa.sedelectronica.es/board/`. La sede oficial de Rionansa
enlaza el tablón, el portal de transparencia y el perfil del contratante. El
tablón consultado es el registro municipal; no se incorporaron el BOC general
ni el servicio de contratación independiente.

También se recorrieron los dos archivos oficiales municipales que publican
anuncios fuera del tablón vigente:

- `https://aytorionansa.com/ayuntamiento/ordenanzas-y-anuncios/` — archivo de
  ordenanzas y anuncios, 20 entradas visibles, con fechas explícitas entre
  1989-12-30 y 2017-12-07.
- `https://aytorionansa.com/ayuntamiento/empleo-publico/` — archivo de empleo
  público, 16 entradas fechadas entre 2024-06-04 y 2026-10-06. Se conservaron
  los enlaces a bases, actas, listas y documentos publicados junto a cada
  entrada.

La lectura del tablón produjo un anuncio vigente: “ANUNCIO APROBACION INICIAL”,
expediente 290/2026, procedimiento “Planificación Presupuestaria”, categoría
“Anuncios”, descripción “APROBACION INICIAL PRESUPUESTRO 2027” y fecha de
publicación 2026-11-25. Se conserva el enlace oficial de vista previa del
documento. En el conjunto de 37 registros, 28 enlazan documentos y se retienen
35 enlaces de adjuntos. Los tres archivos aportan fecha de publicación; el
tablón aporta además expediente, procedimiento, categoría y descripción. No se
crearon fechas de fin ni fechas desde el contenido de los PDF.

En total se visitaron tres páginas en la lectura: el tablón Gestiona y una
página para cada archivo municipal. No había paginación activa en la captura en
vivo; el lector sigue enlaces “siguiente” del archivo y marca truncamiento si
una página falla, se repite o se alcanza su límite de 30 páginas. La prueba
unitaria comprueba una lista paginada y una notificación no urbanística. Todos
los 37 IDs de la captura son únicos y el estado indica `complete: true`.

Los documentos publicados en `https://aytorionansa.com/ayuntamiento/urbanismo/`
son un inventario documental de planeamiento separado de los anuncios. La
página lista documentos del PGOU rotulados como aprobación inicial (2014) y
las Normas Subsidiarias (1993), pero no acredita un inventario actualizado de
proyectos activos. Se conservan como dos entradas documentales en
`evidence/proyectos.jsonl`, con sus 18 y 1 documentos enlazados,
`publication_ready: false` y geometría no disponible. No se infiere su vigencia
actual. Por esta razón no se generan licencias; no se encontró un registro
público municipal fiable de licencias concedidas. `schedule.enabled` y la
jitter de coordenadas faltantes están desactivados.

## Fuentes útiles fuera de esta captura

- Perfil del contratante municipal, enlazado desde la sede:
  `https://aytorionansa.sedelectronica.es/contractor-profile-list`. Es el
  servicio de contratación y queda fuera de este tablón municipal.
- Boletín Oficial de Cantabria: `https://boc.cantabria.es/`. Es un boletín
  provincial general, no un espejo municipal dedicado.
- Portal de transparencia: `https://aytorionansa.sedelectronica.es/transparency`.

## Evidencia y validación

- Captura en vivo mediante `municipio.anuncios_runner.update` con
  `manifest._output_dir` apuntando a `evidence/`: 37 anuncios, 2 páginas de
  archivo más el tablón, `truncated: false`, `complete: true`.
- Páginas fuente y URL final/estado HTTP guardados en
  `evidence/source_pages/`: tablón, archivos de ordenanzas y empleo e inventario
  de urbanismo; HTTP 200 en las cuatro consultas de evidencia.
- Planeamiento documental: 2 entradas, estado de extracción `ok`; sin
  coordenadas ni geometría publicable.
- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
  -m unittest municipio.test_rionansa`: 3 pruebas pasaron.
