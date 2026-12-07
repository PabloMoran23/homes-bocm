# Piornal: anuncios y cobertura urbanística

## Tablón oficial

- Fuente capturada: [Tablón de anuncios de la sede electrónica de Piornal](https://piornal.sedelectronica.es/board/).
- La sede es una instancia oficial de Gestiona. Se configura `anuncios.enabled: true` y la URL oficial en el manifest; el lector compartido conserva todos los registros del tablón, sin filtrar por categoría, tema o fecha.
- La lectura en vivo del 2026-12-06 devolvió **24 anuncios** en **3 páginas/respuestas**: página inicial y dos respuestas de «Más publicaciones»; `clicks: 2`, `truncated: false`, `complete: true`. El tablón no mostró enlace separado a un archivo histórico; se recorrió hasta que desapareció el paginador.
- Categorías publicadas: Empleo Público (10), Órganos de gobierno (8), Anuncios (4), Urbanismo (1) y Bandos (1). Se incluyen también los avisos no urbanísticos. Procedimientos presentes: Selecciones de Personal y Provisiones de Puestos (9), Convocatoria de El Pleno (8), Cesiones de Bienes (3), Concesión de Subvenciones (2), Potestades Administrativas de Carácter Patrimonial (1) y Procedimiento Genérico (1).
- Las 24 filas documentan fecha de publicación y descripción. Fechas disponibles: del **2026-01-30** al **2026-12-03**. Se conservan categoría, procedimiento, expediente, descripción y URL de vista previa del documento. Los identificadores son hashes estables del host Gestiona y UUID del documento. La fuente no ofrece adjuntos separados en las filas del tablón; cada aviso enlaza a su vista previa oficial.
- Evidencia de esta captura: `evidence/board-initial.html`, `evidence/board-page-001.xml`, `evidence/board-page-002.xml`, `evidence/capture_pages.json`, `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. El estado indica 24 filas y lectura completa. La captura está marcada `pendiente` para clasificación posterior.

## Otras fuentes y límites

- La web municipal enlaza a la sede. Su antigua ruta [piornal.es/tablon-de-anuncios](https://www.piornal.es/tablon-de-anuncios) respondió HTTP 404 durante la comprobación; el tablón vigente sí es accesible en la sede oficial indicada arriba.
- [Piornal Informa / Bandomóvil](https://piornal.bandomovil.com/) es un canal municipal de comunicación útil, pero no se verificó como réplica dedicada del tablón oficial. No se mezcla con la captura del tablón.
- El [Boletín Oficial de la Provincia de Cáceres](https://bop.dip-caceres.es/) publica anuncios municipales, pero es un boletín provincial general y no un archivo dedicado exclusivamente al tablón municipal. No forma parte de este conjunto. El perfil de contratante y otros servicios de contratación independientes tampoco se incorporan.

## Planeamiento y proyectos

- El [DOE de 28 de marzo de 2023](https://doe.juntaex.es/otrosFormatos/html.php?anio=2023&doe=600o&xml=2023060994) afirma que Piornal no posee instrumento de planeamiento urbanístico municipal y que el instrumento en vigor aplicable es el Plan Territorial del Valle del Jerte.
- La [consulta oficial SITEX](https://sitex.juntaex.es/SITEX/planeamiento?ptofigura=35467) permite consultar figuras de planeamiento municipal y territorial. No es un inventario de expedientes/proyectos municipales de Piornal ni se verificó en ella un feed público de tales proyectos. Por ello `proyectos.enabled: false`; la cobertura de proyectos municipales y sus expedientes es inexistente en este adaptador. El planeamiento territorial aplicable se mantiene como enlace de referencia, separado de los anuncios capturados.
- `licencias.enabled: false`: no se verificó un registro público de licencias concedidas. `schedule.enabled: false` y `geocode.jitter_missing: false` según el alcance del adaptador.

## Validación

- `python -m unittest municipio.test_piornal`: 3 pruebas correctas.
- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: `status: ok`, 24 filas, dos clics, sin truncamiento.
