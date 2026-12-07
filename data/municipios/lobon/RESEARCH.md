# Lobón — INE 06072

Verificación y captura local: 2026-12-06. La captura en vivo devolvió **26 avisos**
con `complete: true`; los 26 quedaron `pendiente` para clasificación posterior.

## Fuentes oficiales consultadas

- [Tablón municipal](https://lobon.es/tablon.php), página pública enlazada desde la web
  del Ayuntamiento. Se visitó una página: 5 avisos visibles (2016-04-22 a
  2023-01-27). [Archivo Atom del tablón](https://lobon.es/atomtablon.php), una
  página con los mismos cinco avisos y contenido/documentos; se deduplicaron con
  el listado web. Fechas tomadas del contenido explícito de cada aviso. Se conserva
  un adjunto con URL válida; el enlace antiguo publicado como `http://20211116133814.pdf (lobon.es)`
  está mal formado y no se devuelve como enlace.
- [Tablón Virtual del Ayuntamiento de Lobón en Diputación de Badajoz](https://accede.dip-badajoz.es/portal/noEstatica.do?opc_id=268&ent_id=138&idioma=1),
  listado público con carga JSON de solo lectura y token anónimo de sesión. Se
  visitaron su página y la petición de listado: **1 aviso**, «PROGRAMAS DE
  SUBVENCIONES PARA LA CONSTRUCCION DE NUEVA VIVIENDA Y REHABILITACION DE VIVIENDA
  USADA PARA JOVENES MENORES DE 35 AÑOS PARA EL AÑO 2024». La sede declara tipo
  «Expedientes varios», creación 2024-01-14 y publicación 2024-11-18; no expone
  documentos adjuntos en el listado consultado.
- [Índice municipal de anuncios en el BOP](https://lobon.es/bop.php), listado
  dedicado a Lobón que enlaza los avisos concretos del [BOP de Badajoz](https://www.dip-badajoz.es/bop/).
  Una página, **20 avisos** publicados entre 2025-12-26 y 2026-11-30; no mostraba
  enlace de siguiente página ni controles de paginación. Se incluyen las entradas
  individualizadas del espejo municipal, con número de anuncio BOP y fecha
  `FechaSolicitada` expresamente incluida en el enlace. No se consultó el BOP
  general como fuente independiente.
- La sede también ofrece su [Perfil del Contratante](https://accede.dip-badajoz.es/portal/noEstatica.do?opc_id=271&ent_id=138&idioma=1).
  Es un servicio de contratación separado, no una página del tablón ni archivo de
  avisos municipales, y no forma parte de esta captura.

## Resultado y cobertura

La unión deduplicada contiene 5 avisos del tablón municipal/Atom, 1 del tablón
virtual de Diputación y 20 del espejo municipal del BOP. Hay 26 fechas de
publicación explícitas (rango global 2016-04-22 a 2026-11-30). Categoría/tipo,
expediente y fecha de creación se conservan cuando la sede o el índice los
proporcionan; en las demás filas quedan vacíos. No se infieren fechas a partir de
la hora de captura.

Petición viva realizada por `municipio.anuncios_runner.update` con `manifest._output_dir`
en `evidence/`: 5 páginas/peticiones de fuente, 4 clics equivalentes, 26 filas,
`truncated: false`, `complete: true`. Evidencias: `evidence/anuncios.jsonl` y
`evidence/anuncios_state.json`. Todos los enlaces devueltos son HTTP(S) absolutos;
no se usó acceso autenticado ni se escribió en el sitio.

No se encontró un inventario municipal independiente y fiable de proyectos o
planeamiento: `proyectos.enabled: false`. La presencia de avisos del BOP con
temas urbanísticos no constituye un feed de planeamiento; la captura de anuncios
permanece completa según las fuentes públicas enumeradas. Licencias y calendario
se desactivan y no se asigna geometría.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_lobon -v`:
3 pruebas correctas. Cubren un aviso de empleo (no urbanismo), metadatos de fecha
del BOP y recorrido/deduplicación de una paginación de dos páginas.
