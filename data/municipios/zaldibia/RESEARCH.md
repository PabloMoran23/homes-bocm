# Zaldibia: fuentes y captura municipal

## Fuentes oficiales revisadas

- [Web oficial del Ayuntamiento de Zaldibia](https://www.zaldibia.eus/). La portada vigente enlaza a la sede electrónica, al perfil de contratante y a páginas informativas. No expone un índice público navegable de anuncios municipales ni un archivo de publicaciones de urbanismo.
- [Sede electrónica municipal de Zaldibia](https://udal.egoitza.gipuzkoa.eus/WAS/AYTO/USCServicioCiudadanoVer15WEB/home.do?De=CA078), alojada por la Diputación Foral de Gipuzkoa. El [mapa de la sede](https://udal.egoitza.gipuzkoa.eus/WAS/AYTO/USCServicioCiudadanoVer15WEB/mapa.do?ayto=78) identifica «Exposición pública» y «OPE Ofertas de empleo» como listas públicas municipales.
- [Expedientes en exposición pública](https://erakunde.egoitza.gipuzkoa.eus/?De=07815) es el tablón municipal dedicado enlazado desde la sede. Su respuesta oficial, consultada el 2026-12-06, dice que no se han encontrado expedientes (también lo confirma en euskera). Se conserva esta lectura como una lista vacía confirmada, no como fallo de acceso.
- [Listado municipal de ofertas de empleo](https://erakunde.egoitza.gipuzkoa.eus/WAS/CORP/LLEHautaketaProzesuakWEB/concursosAytos/078?idioma=es) es una lista específica de Zaldibia alojada en la plataforma oficial de Gipuzkoa. Se capturaron las tres convocatorias que todavía expone, junto con sus páginas de detalle y adjuntos. La lista estaba en una sola página en esta lectura; el lector sigue «Siguiente»/paginación si aparece.
- [Perfil de contratante de Zaldibia](https://www.zaldibia.eus/eu/kontratatzailearen-profila) es un enlace municipal útil para contratación, pero conduce a un servicio independiente de contratación y queda fuera de esta captura. El [Boletín Oficial de Gipuzkoa](https://egoitza.gipuzkoa.eus/gao-bog/castell) es el boletín provincial general; no se ha tratado como tablón municipal ni se ha mezclado con las listas municipales.

## Captura en vivo

Ejecutada mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`, el 2026-12-06. Resultado: `status=ok`, 3 registros, `truncated=false`, estado `complete=true`. Los tres registros quedan con `clase=pendiente` para clasificación posterior. La unión de las fuentes no produjo duplicados.

Páginas consultadas durante esta lectura (5 peticiones con contenido):

1. Tablón municipal de exposición pública: [respuesta](https://erakunde.egoitza.gipuzkoa.eus/?De=07815), cero expedientes y mensaje explícito de lista vacía.
2. Índice municipal de empleo: [página 1](https://erakunde.egoitza.gipuzkoa.eus/WAS/CORP/LLEHautaketaProzesuakWEB/concursosAytos/078?idioma=es), 3 convocatorias, sin enlace de página siguiente.
3. [Detalle 2022ILAK0001](https://erakunde.egoitza.gipuzkoa.eus/WAS/CORP/LLEHautaketaProzesuakWEB/concursosAytos/5794/0/78/ver): expediente, título, periodo de inscripción y adjunto oficial disponibles. No muestra fecha de publicación del BOG.
4. [Detalle 2022ILAK0003](https://erakunde.egoitza.gipuzkoa.eus/WAS/CORP/LLEHautaketaProzesuakWEB/concursosAytos/5793/0/78/ver): fecha de publicación BOG `2023-02-14`, periodo de inscripción y adjunto oficial.
5. [Detalle 2022/ILAK/0002](https://erakunde.egoitza.gipuzkoa.eus/WAS/CORP/LLEHautaketaProzesuakWEB/concursosAytos/5792/0/78/ver): fecha de publicación BOG `2022-12-27`, periodo de inscripción y adjunto oficial.

Las tres convocatorias muestran el periodo `2023-04-11`–`2023-05-09`. No se convirtió el periodo de inscripción en fecha de publicación. La categoría conservada por la fuente es «Ofertas de empleo público». Los títulos, expedientes, páginas de origen y URLs de adjuntos se conservan en `evidence/anuncios.jsonl`; el recuento y la finalización constan en `evidence/anuncios_state.json`.

## Cobertura y límites

El lector recorre el tablón de exposición pública y el índice de OPE dedicado al municipio, sigue cualquier enlace de paginación del índice, lee las páginas de detalle y deduplica por identidad estable de fuente/documento. Un error de página, bucle o límite marca la lectura `truncated`. Esta captura no incorpora el boletín provincial general ni el servicio independiente de contratación.

No se encontró en la web municipal ni en la sede un índice general adicional de anuncios ni un archivo municipal específico de números del BOG. El contenido en exposición pública estaba vacío de forma verificable, mientras que la lista OPE sí aportó tres avisos históricos aún expuestos. No se halló un inventario oficial municipal de proyectos urbanísticos con cobertura fiable; por eso `proyectos.enabled=false`. La web municipal conserva algunos documentos y noticias sueltas, pero no una relación estable de expedientes de planeamiento. `licencias.enabled=false` porque tampoco se verificó un registro público fiable de licencias.
