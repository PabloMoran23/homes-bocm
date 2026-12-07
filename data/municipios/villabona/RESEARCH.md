# Villabona — INE 20075

Verificado el 2026-12-07. Captura pública, de solo lectura.

## Tablón, anuncios y cobertura

La página municipal [Anuncios](https://www.villabona.eus/es/anuncios) identifica su contenido como «Tablón de anuncios municipal». Es el espejo municipal de publicaciones, incluidas las enlazadas como «Publicación BOG». La página [Tablón de anuncios](https://www.villabona.eus/es/tablon-de-anuncios) también se consultó; sirve de índice de servicios y no contiene filas de anuncios. El lector recorre las dos páginas, la lista municipal de [Ofertas de empleo](https://www.villabona.eus/es/ofertas-empleo) y la lista de [Subvenciones](https://www.villabona.eus/es/subvenciones), incluidas las subvenciones finalizadas que expone la última.

Captura en `evidence/` mediante `municipio.anuncios_runner.update`: **17 avisos**, 4 páginas visitadas, `truncated: false`. Desglose deduplicado por documento: 7 anuncios del espejo municipal, 2 filas de empleo y 8 subvenciones (7 en vigor y 1 finalizada). No se encontró paginación ni un archivo histórico en estas listas. La lectura no incluye documentos históricos que el portal no expone en esas páginas.

Los documentos y enlaces se conservan tal como los publica el ayuntamiento. El espejo de Anuncios contiene solicitudes de cambio de titularidad funeraria, una notificación foral, exposición de listas de jurados, el plan de contratación de 2026, una aprobación inicial de estudio de detalle y un anuncio de la Mancomunidad Loatzo. La página de empleo enlaza dos convocatorias; la de subvenciones presenta siete convocatorias vigentes y una finalizada. El lector no filtra por tema. No se asigna fecha de publicación a las filas porque las páginas no la muestran. En subvenciones se conservan como `plazo_inicio` y `plazo_fin` las fechas que el encabezado «Plazo» identifica; están normalizadas a ISO. Categoría original disponible: «OFERTA DE EMPLEO PÚBLICO» y «Subvenciones»; no se publica número de expediente ni procedimiento en estas filas.

La interfaz ofrece euskera y castellano. Se inspeccionaron las páginas vascas correspondientes y representan el mismo contenido traducido; se usa la lista española como representación canónica para no duplicar los mismos avisos. Cada respuesta HTML consultada se conserva en `evidence/` con un nombre SHA-256 corto. Los documentos enlazados se guardan como URLs oficiales y no se descargan.

El host convencional de Gestiona `https://villabona.sedelectronica.es/board/` responde «Sede Electrónica Indeterminada» y no está enlazado desde las páginas municipales actuales. Se verificó la alternativa oficial del ayuntamiento descrita arriba. No se trató ese host sin configurar como un tablón municipal activo. El portal `www.villabona.eus` presenta un problema de cadena de certificado en el entorno de captura; las páginas públicas se leyeron mediante HTTPS con verificación de certificado desactivada, sin iniciar sesión ni enviar datos.

Fuentes útiles que no se incorporan como tablones municipales: el [Perfil del contratante municipal](https://www.villabona.eus/es/perfil-de-contratante) remite a procedimientos de contratación en la plataforma de contratación separada; el [Boletín Oficial de Gipuzkoa](https://egoitza.gipuzkoa.eus/es/tablon-anuncios) es el boletín provincial general. El espejo municipal ya incluye los documentos BOG que enlaza para sus avisos. No se rastrea el boletín provincial general ni el servicio independiente de contratación.

## Planeamiento, licencias y otros pasos

La lista municipal incluye el aviso «Estudio de detalle. Aprobación inicial», pero no se verificó un feed completo y fiable de expedientes de planeamiento; `proyectos.enabled: false`. No se verificó un registro público adecuado de licencias; `licencias.enabled: false`. `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_villabona`: 3 pruebas pasan (aviso no urbanístico, enlace de paginación e identidad estable por documento). La captura en `evidence/anuncios.jsonl` contiene 17 filas con IDs únicos; `evidence/anuncios_state.json` registra `complete: true`.
