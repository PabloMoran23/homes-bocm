# Fuensanta de Martos — INE 23034

Investigación y captura verificable el 6 de diciembre de 2026. La salida primaria
es el tablón de anuncios oficial de la sede electrónica municipal Gestiona.

## Fuentes oficiales y alcance

- [Tablón municipal](https://fuensantademartos.sedelectronica.es/board/) — HTTP 200
  desde acceso público de solo lectura. El enlace «Tablón de Edictos» de la
  [web municipal](https://fuensantademartos.es/) lleva a esta sede. Se conserva
  cada categoría publicada; no se aplican filtros de tema ni fecha.
- [Sede electrónica, inicio](https://fuensantademartos.sedelectronica.es/info.0) —
  la página indexa el tablón, aunque su URL de inicio redirigió en bucle al probarla.
  La URL directa del tablón sí respondió correctamente.
- [Urbanismo municipal](https://www.fuensantademartos.es/ayuntamiento/urbanismo/) —
  página de noticias sobre obras/servicios, no un listado de edictos ni un inventario
  verificable de expedientes de planeamiento; no se mezcla con la captura de anuncios.
- [Consulta de planeamiento SITUA](https://ws132.juntadeandalucia.es/situadifusion/pages/search.jsf?cid=4112)
  y [Registro de instrumentos urbanísticos de la Junta](https://www.juntadeandalucia.es/organismos/viviendajuventudyordenaciondelterritorio/areas/urbanismo/planeamiento/paginas/registro-instrumentos-urbanisticos.html)
  ofrecen acceso documental oficial al planeamiento. La página municipal de
  [transparencia sobre mapas de ordenación](https://www.cumpletransparencia.es/Fuensantademartos/Ordenacion/planes-de-ordenacion-urbana-y-mapas-de-planos)
  remite a esa consulta. No se verificó un feed municipal vivo de proyectos o
  expedientes urbanísticos para producir la salida normal de proyectos, por lo que
  `proyectos.enabled` permanece `false`. Esto no desactiva ni limita la captura de
  anuncios de urbanismo del tablón.
- El [BOP de Jaén](https://bop.dipujaen.es/) es el boletín provincial general y no
  se agrega como fuente municipal. No se halló un archivo dedicado a Fuensanta de
  Martos alojado por la Diputación; las referencias del tablón a edictos BOP son
  documentos individuales del tablón, no una captura del BOP general. Tampoco se
  incorpora el perfil de contratante, que es un servicio de contratación aparte.

En la página directa se encontró una lista Gestiona con «Mostrar más»; no había
un enlace de archivo/histórico separado en la página revisada. Se consumió la
página inicial y una respuesta AJAX de paginación, siguiendo el lector Gestiona
compartido hasta que no quedaron más filas. La captura recuperó **18 anuncios** y
el estado fue `complete: true` (`truncated: false`). Esto certifica que se agotó
la lista pública expuesta en esa lectura; no afirma cobertura de un archivo
histórico no ofrecido por el tablón.

## Resultado y datos de origen

- Feeds/listados oficiales consultados: un tablón municipal, enlazado desde la
  página institucional. No se combinó con el BOP provincial ni con contratación.
- Páginas visitadas por el lector: 2 (página inicial + 1 petición «Mostrar más»);
  `clicks: 1`, 18 filas únicas. IDs estables derivados por el lector compartido
  del host de sede y el ID documental Gestiona.
- Categorías literales observadas: `Anuncios`, `Empleo Público` y
  `Órganos de gobierno`. Se capturaron registros de todas las categorías.
- Fechas de publicación disponibles: 2025-01-13 a 2026-12-04. El tablón proporciona
  título, URL oficial de vista previa del documento, expediente, procedimiento,
  categoría, descripción y fecha de publicación. La fecha de fin no apareció en
  estas filas. Los registros quedan con `clase: pendiente` para clasificación
  posterior.
- La lectura viva quedó preservada en `evidence/anuncios.jsonl` y
  `evidence/anuncios_state.json`; incluye 18 filas y el URL consultado.

No se detectó una página de anuncios inaccesible ni una página fallida durante la
paginación. La página `info.0` tuvo una redirección en bucle en la comprobación
independiente; el tablón directo y el enlace municipal al mismo servicio permitieron
la captura completa de la lista expuesta. No se afirma que el contenido histórico
retirado del tablón esté archivado públicamente.

## Configuración y validación

`anuncios.enabled: true` y `anuncios.board_url` fijan el tablón oficial. El lector
compartido `municipio.gestiona_board.read_board` conserva los metadatos de origen,
recorre «Mostrar más» y no filtra por tema. Licencias y calendario quedan
inactivos; `geocode.jitter_missing: false`. No se inventan fechas ni coordenadas.

Prueba ejecutada con el intérprete solicitado:

```text
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_fuensanta_de_martos -v
Ran 2 tests ... OK
```

La prueba cubre un aviso de empleo (no urbanismo), su categoría/fecha/URL y una
lectura de dos páginas que conserva filas de ambas. La captura viva se ejecutó
mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a
`evidence/`: `status=ok`, 18 filas, 1 clic, `truncated=false`.
