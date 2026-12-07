# Casinos — fuentes y cobertura

## Tablón municipal

Fuente principal: [Tauler d'anuncis de la Seu Electrònica de l'Ajuntament de Casinos](https://casinos.sede.dival.es/tablondeanuncios/default.aspx), alojado en la plataforma Sedipualba de la Diputación de Valencia. La [portada de la sede](https://casinos.sede.dival.es/) enlaza este tablón como «Tauler d'Anuncis Electrònic». El [aviso legal](https://casinos.sede.dival.es/aviso-legal.aspx) identifica al Ajuntament de Casinos como titular de la sede.

El listado vigente tiene el filtro «Totes les àrees» (incluye el área General) y dos páginas. Se visitaron ambas: 30 anuncios en la primera y 7 en la segunda. No se aplican filtros de materia ni de fecha. También se recorrió el archivo público de anuncios retirados disponible en `https://casinos.sede.dival.es/tablondeanuncios/default.aspx?pub=false`, con el filtro «Tots els anys» (años 2011–2026): las páginas 1–7 contienen 30 registros cada una. La página 8 anunciada por el selector se visitó; el propio sitio respondió «No s'han trobat anuncis». Se trata de una página terminal vacía y no de un fallo de lectura.

Se consultaron las páginas de detalle de los 247 anuncios únicos; conservan el código del anuncio y los documentos adjuntos con enlaces de consulta y descarga. La [suscripción RSS](https://casinos.sede.dival.es/tablondeanuncios/tablon_rss.aspx) publica 20 elementos recientes, ya incluidos en el listado paginado; no amplía la cobertura. Los identificadores de anuncio del tablón sirven como claves estables y se guardan bajo `documento_id` y `codigo_anuncio`, no como expediente administrativo.

### Captura local

Captura en `evidence/`, realizada con `municipio.anuncios_runner.update` el 2026-12-05 UTC:

- 10 páginas de listado visitadas: 2 vigentes y 8 del archivo (la última confirma que está vacía); también se visitaron 247 páginas de detalle.
- 37 filas vigentes y 210 filas archivadas; unión deduplicada: **247 anuncios**.
- `truncated: false`; la lectura de listados y páginas de detalle terminó sin fallos.
- 247/247 tienen fecha de publicación documentada en el tablón, entre `2021-12-28` y `2026-12-02`; 237 incluyen además la fecha final de exposición.
- 247/247 conservan el área/categoría original «General» y código de anuncio. El tablón no ofrece procedimiento ni expediente administrativo separado.
- 246 anuncios ofrecen uno o más documentos adjuntos; el otro no lista adjuntos. El detalle incluye descripción en 10 avisos.
- Los 247 registros quedan como `clase: pendiente` para clasificación posterior.

Evidencia producida: [anuncios.jsonl](../../../evidence/anuncios.jsonl) y [anuncios_state.json](../../../evidence/anuncios_state.json). La página de anuncios tiene además suscripción RSS, pero solo con los 20 elementos más recientes. La sede ofrece la sección de certificación de publicaciones, no una lista adicional de avisos; no se incluyó como fuente de avisos. El tablón puede contener anuncios de distintos organismos cuando estos se exponen allí; se capturaron todos los registros que la lista municipal ofrece, sin filtrar por organismo o asunto.

El tablón enlaza también la [Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/), que es un servicio de contratación separado y no forma parte de este lector. El [Boletín Oficial de la Provincia de Valencia](https://bop.dival.es/) es el boletín provincial general; tampoco es un espejo dedicado al municipio. Los anuncios que el Ayuntamiento publica en su tablón sí quedan incluidos, aunque mencionen anuncios del BOP.

## Planeamiento y proyectos

No se verificó un feed municipal fiable de proyectos de planeamiento: la sede municipal enlaza el catálogo de trámites y el tablón, pero no un inventario de expedientes urbanísticos con registros públicos consultables. La Generalitat dispone de información oficial de planeamiento, incluido el [Registro Autonómico de Instrumentos de Planeamiento Urbanístico (REPLA)](https://mediambient.gva.es/es/web/urbanismo/registro-autonomico-de-instrumentos-de-planeamiento-urbanistico) y un [conjunto de datos de zonificación urbanística](https://dadesobertes.gva.es/es/dataset/planeamiento-urbanistico-de-la-comunitat-valenciana-zonificacion-urbanistica). Estas fuentes registran instrumentos aprobados y cartografía, pero no constituyen un feed de proyectos municipales activos o de expedientes publicados; por ello `proyectos.enabled: false`. Los anuncios municipales de planeamiento que se publiquen en el tablón se conservan en anuncios.

La sede lista el trámite «Declaració responsable - Urbanisme», pero no un registro público fiable de licencias concedidas; por ello `licencias.enabled: false`. No se verificó una agenda municipal fiable, por lo que `schedule.enabled: false`. No se infieren coordenadas.

## Implementación y validación

El adaptador [casinos.py](../../../municipio/adapters/casinos.py) recorre ambos listados paginados, sigue cada enlace de detalle, conserva metadatos expuestos y deduplica por código de anuncio con un identificador estable namespaced por sede. Los fallos de página o detalle se reflejan como `truncated: true`.

Prueba requerida ejecutada con el intérprete local del lote:

```text
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_casinos
Ran 2 tests — OK
```

La prueba cubre un aviso de empleo (no urbanismo), fechas y una lista con más de una página.
