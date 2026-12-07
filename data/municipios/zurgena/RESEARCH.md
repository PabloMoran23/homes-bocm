# Zurgena — INE 04103

Verificación de fuentes y captura en vivo: 2026-12-06 (Europe/Madrid).

## Tablones oficiales y cobertura

- Tablón actual Gestiona: <https://zurgena.sedelectronica.es/board/>. Respuesta HTTP
  200. Se usa el lector compartido `municipio.gestiona_board.read_board`, que sigue
  la paginación Wicket con sesión y conserva IDs estables, expediente, título,
  categoría, procedimiento, descripción, fecha publicada y enlace al documento.
- Sede electrónica y navegación: <https://zurgena.sedelectronica.es/info.0>.
  La página oficial anuncia el Tablón de anuncios y muestra categorías como
  Patrimonio, Recursos Humanos, Contratación y Subvenciones. No se aplican filtros.
- Archivo histórico público de la sede de Diputación dedicado a Zurgena:
  <https://www.dipalme.org/Servicios/cmsdipro/index.nsf/tablonhp_view.xsp?p=SedeZurgena>.
  La navegación enlaza también «Últimos Anuncios Tablón», «Anuncios Tablón por
  Tema» y el «Tablón Provincial». Se consultaron las páginas municipales
  <https://www.dipalme.org/Servicios/cmsdipro/index.nsf/tablon_view_entidad.xsp?p=SedeZurgena>
  y
  <https://www.dipalme.org/Servicios/cmsdipro/index.nsf/tablon_view_categoria123.xsp?p=SedeZurgena>.
  La vista temática es el mismo conjunto por categorías; se considera dentro de
  la cobertura y no se usa un filtro de tema.
- La web municipal expone otro archivo anual de anuncios (años 2017–2022 en la
  vista indexada):
  <https://www.zurgena.es/Servicios/cmsdipro/index.nsf/tablonhp_view.xsp?p=Zurgena>.

Las consultas locales a las cuatro vistas históricas/de apoyo anteriores reciben
HTTP 200 pero entregan una página de desafío automatizado de Dipalme (marcadores
TSPD/bobcmn), o una respuesta «Request Rejected» en la web municipal. No se
intentó superar el control. Las fuentes y sus páginas están verificadas como
enlaces oficiales, pero sus filas históricas no son legibles mediante acceso
público automatizado en esta captura. Por ello el adapter une los avisos Gestiona
disponibles y devuelve `truncated=true`; `anuncios_state.json` queda con
`complete=false`. La captura actual sí obtuvo avisos reales y no vacíos.

La portada Gestiona respondió con una sola página y 8 avisos; no mostró botón de
carga adicional (`clicks=0`). Los avisos cubren convocatoria de órganos, campaña
comercial, negociación de personal, acta plenaria, bando de quemas y exposición
de candidatos a jurado, entre otros. Todos los registros disponibles conservan
categoría y procedimiento publicados, expediente, descripción y URL oficial
`preview-document`. Fechas de publicación expresas: 2025-02-10 a 2026-12-04; no
se observaron fechas de fin expresas. No se dedujeron fechas ni categorías.

## Fuentes próximas fuera de la captura

- El Ayuntamiento enlaza su perfil del contratante/PCSP desde la sede. Es un
  servicio de contratación separado, no el tablón municipal ni un archivo del
  tablón, y queda fuera de este conjunto.
- El BOP de Almería es un boletín provincial general, no el tablón dedicado a
  Zurgena. No se mezcla en la captura.
- La página del Ayuntamiento sobre el PGOU
  <https://www.dipalme.org/Servicios/cmsdipro/index.nsf/noticias.xsp?documentId=A4C4645276A78504C12582180026F60C&p=Zurgena>,
  el documento PGOU
  <https://www.dipalme.org/Servicios/Informacion/Informacion.nsf/81A043B6F0B03DB1C12581FD0061F7E3/%24file/PGOU%20ZURGENA%202017.pdf>
  y las publicaciones de planeamiento en BOJA (por ejemplo,
  <https://www.juntadeandalucia.es/boja/2018/218/56>) son documentos puntuales.
  No se encontró un inventario municipal completo y actualizable de expedientes
  de planeamiento. `proyectos.enabled=false` evita presentar esos documentos
  aislados como feed completo; los anuncios de planeamiento encontrados en el
  tablón se conservan en la captura general. Licencias no tiene un registro
  público verificado. La programación queda desactivada y
  `geocode.jitter_missing=false`.

## Resultado y validación

- Captura en `evidence/` mediante
  `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a ese
  directorio: 8 avisos, 0 clics, 8 `clase=pendiente`, 0 duplicados en el tablón
  actual y estado parcial por las vistas históricas protegidas.
- `evidence/anuncios.jsonl` conserva el resultado y
  `evidence/anuncios_state.json` registra `complete: false`.
- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
  -m unittest municipio.test_zurgena -v`: 3 pruebas correctas. Cubren un aviso
  no urbanístico con metadatos originales y el recorrido de más de una página
  con el lector compartido.
- Solo se realizaron lecturas públicas; no se accedió a contratación ni al BOP,
  y no hubo escrituras externas.
