# La Zarza (Badajoz): fuentes y cobertura

## Tablón oficial

- Fuente capturada: [Tablón de anuncios de la sede electrónica](https://aytolazarza.sedelectronica.es/board/).
- Plataforma: Gestiona (`aytolazarza.sedelectronica.es`). El manifest usa el lector compartido `municipio.gestiona_board` y no filtra por tema, procedimiento, categoría ni fecha.
- Captura local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`, generados con `municipio.anuncios_runner.update` el 2026-12-05. Resultado: 6 avisos, 1 página inicial, 0 clics de paginación, `truncated=false` y `complete=true`.
- Metadatos de los 6 registros: título, URL oficial del documento, UUID, expediente, procedimiento, categoría, descripción y fecha de publicación. La fuente no mostró fecha de fin. Las fechas publicadas van del 2018-08-03 al 2026-11-27. Los enlaces `preview-document` de cada fila se conservan como URL del documento.
- Avisos representados en el conjunto capturado: selección de empleo (2026-11-27), acta de pleno (2026-11-24), adjudicación/enajenación patrimonial (2026-11-23), modificación de ordenanza fiscal (2026-11-12), Plan de Empleo Social (2018-12-10) y Punto de Información Catastral (2018-08-03). Se incluyeron todas las filas visibles, también los temas no urbanísticos.
- El tablón no mostró el botón «Más publicaciones» ni un enlace de archivo. El lector comprobó una respuesta completa de la lista publicada en esa ruta; no se encontró un archivo histórico público adicional en la sede. La portada `info.0` del host redirigió en bucle al consultarla directamente, pero el tablón independiente respondió correctamente.

## Otras fuentes oficiales comprobadas

- [Web oficial del Ayuntamiento](https://lazarza.net/): enlaza la sede `aytolazarza.sedelectronica.es`, publica noticias municipales y noticias sobre el avance del nuevo PGM. No expone un segundo tablón/gazeta municipal ni un inventario verificable de expedientes de planeamiento; la noticia del PGM y las sesiones informativas no constituyen un feed de proyectos. Por ello `proyectos.enabled=false`. Los avisos formales que publique la sede quedan cubiertos por el tablón anterior.
- [Perfil del contratante municipal](https://lazarza.net/ayuntamiento/perfil-del-contratante/): enlace útil, pero es un servicio específico de contratación independiente, fuera de esta captura.
- [Boletín Oficial de la Provincia de Badajoz](https://www.dip-badajoz.es/eli): publica edictos provinciales de La Zarza, pero no es un boletín municipal ni un archivo dedicado exclusivamente al municipio; queda fuera del alcance indicado.
- Se comprobó un enlace del Portal del Ciudadano de la Diputación de Badajoz (`accede.dip-badajoz.es/portal/tablonVirtual.do`, entidad 174), pero el propio portal identifica la entidad como Berlanga; no es un espejo de La Zarza y se excluyó. La sede municipal, en cambio, confirma La Zarza mediante la dirección `ayuntamiento@lazarza.es` y el teléfono 924 366 001.
- Se descartó `https://lazarza.sedelectronica.es/` como homónimo: muestra contacto telefónico 983 825 050, mientras el Ayuntamiento de La Zarza (Badajoz) publica el 924 366 001 y enlaza `aytolazarza.sedelectronica.es`.

No se detectó una denegación de acceso en el tablón oficial. El límite de cobertura es que solo se pudieron capturar las publicaciones que la sede expone actualmente en `/board/`; no ofrece archivo público adicional allí. No se consultó el BOP provincial general ni el servicio independiente de contratación como si fueran tablones municipales.
