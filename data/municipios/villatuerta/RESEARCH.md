# Villatuerta — INE 31257

Verificación y captura pública: 6 de diciembre de 2026.

## Tablón municipal

Fuente oficial principal: https://sedeelectronica.villatuerta.es/tablondeanuncios/default.aspx
Es el tablón de la sede de Villatuerta en Sedipualb@. Se comprobó también la página
principal https://sedeelectronica.villatuerta.es/ y su enlace «Ver todos los anuncios».
El tablón ofrece una lista general con todas las áreas (Acuerdos y resoluciones,
Bando, Convocatorias y concursos, Edictos, Empleo público, Otras AAPP y Otros), un
RSS https://sedeelectronica.villatuerta.es/tablondeanuncios/tablon_rss.aspx y la
vista pública https://sedeelectronica.villatuerta.es/tablondeanuncios/default.aspx?pub=false.
Esta última expone los anuncios anteriores como ventana de hasta 30 entradas, sin
enlace público de siguiente página en el HTML observado. Se capturó su unión con
la lista actual y se siguieron todos los enlaces individuales y adjuntos. El RSS
confirma los tres avisos vigentes visibles al capturar; no es una fuente histórica.

Captura ejecutada con `municipio.anuncios_runner.update` y `manifest._output_dir`
apuntando a `evidence/`. Resultado: **33 anuncios**, 33 detalles consultados y 159
adjuntos enlazados. Las listas y páginas individuales sumaron 35 páginas HTTP
(más una comprobación separada del RSS). Las fechas explícitas de exposición van
del 2026-05-06 al 2026-11-06 y las fechas fin del 2026-06-04 al 2027-01-31; se
normalizaron a ISO. Cada registro conserva título, URL oficial e ID de anuncio;
los detalles aportan texto descriptivo y los enlaces/títulos de documentos. El
listado no muestra categoría ni procedimiento por anuncio y los detalles
consultados tampoco los exponen como campos estructurados, así que no se
inventaron.

**Cobertura parcial:** la vista de anteriores devolvió exactamente 30 elementos y
no publicó control de paginación. Por precaución el lector devuelve
`truncated=true`; el estado local es `complete: false`. Podrían quedar anuncios
anteriores fuera de esa ventana. No se filtraron anuncios por tema: la captura
incluye empleo, padrón, actas, modificaciones presupuestarias, notificaciones,
planeamiento y demás materias que devuelve el tablón. El BON general y el Portal
de Contratación de Navarra son fuentes independientes, no espejos dedicados del
tablón municipal, por lo que no se mezclaron en este conjunto. Enlaces útiles:
https://bon.navarra.es/ y https://hacienda.navarra.es/sicpportal/.

## Planeamiento / proyectos

Gobierno de Navarra mantiene el Sistema de Información Urbanística de Navarra
(SIUN), que permite consultar documentos técnicos y planos georreferenciados de
instrumentos municipales: https://www.navarra.es/es/territorio-paisaje-y-urbanismo/descargas.
La página oficial de exposición pública explica que los resultados se publican en
el BON y/o SIUN:
https://www.navarra.es/es/territorio-paisaje-y-urbanismo/planes-y-proyectos-en-exposicion-publica.
La documentación oficial confirma instrumentos de planeamiento de Villatuerta,
pero no se verificó un feed municipal fiable y consultable como inventario de
proyectos para extracción recurrente. `proyectos.enabled` queda desactivado; no
se generan proyectos inventados a partir de avisos aislados. El BON general no se
trata como tablero municipal dedicado.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_villatuerta`
pasó: 2 pruebas, incluido un aviso de padrón no urbanístico, fechas ISO y la unión
deduplicada de varias páginas/listas. Captura local: `evidence/anuncios.jsonl` y
`evidence/anuncios_state.json`; 33 registros reales, estado parcial por el límite
de la vista histórica indicado arriba.
