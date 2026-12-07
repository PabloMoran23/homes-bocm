# Canena — INE 23020

Verificación en vivo: **2026-12-06**. Código INE `23020`, provincia Jaén,
comunidad autónoma Andalucía.

## Tablón y cobertura

- Tablón oficial Gestiona: https://canena.sedelectronica.es/board/ — HTTP 200.
  Se usó `municipio.gestiona_board.read_board` mediante
  `municipio.anuncios_runner.update`. La lectura visitó la portada del tablón,
  no encontró botón «Mostrar más» y devolvió **4 avisos**, `clicks: 0`,
  `truncated: false`, `complete: true`. No se aplicaron filtros.
- Inicio de la sede: https://canena.sedelectronica.es/info.0 — HTTP 200. Su
  bloque «Tablón de anuncios» muestra una vista previa del mismo tablón.
- La captura está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
  Hora de captura: `2026-12-06T09:36:52.921789+00:00`. Los cuatro registros
  aportan fecha explícita de publicación, expediente, procedimiento, categoría,
  descripción y URL de documento:
  - «ACTA DE SELECCIÓN MAESTRA», 2026-12-03, expediente 230/2025,
    procedimiento «Subvenciones Solicitadas a Otra Administración», categoría
    «Anuncios»:
    https://canena.sedelectronica.es/preview-document/d24badc6-7119-4075-ac0c-70ea03a37323
  - «Anuncio del orden de prelación definitivo y constitutivo de la Bolsa de
    Empleo [Sede/Tablón]», 2026-11-10, expediente 265/2026, procedimiento
    «Selecciones de Personal y Provisiones de Puestos», categoría «Empleo
    Público»:
    https://canena.sedelectronica.es/preview-document/7556cbc8-fed4-4bed-a386-5b9551c802b2
  - «Anuncio acta tribunal», 2026-11-06, expediente 265/2026, procedimiento
    «Selecciones de Personal y Provisiones de Puestos», categoría «Empleo
    Público»:
    https://canena.sedelectronica.es/preview-document/68786f14-4fa2-49a2-b4a5-1e08e0b3d16f
  - «LISTA DEFINITIVA CANDIDATOS A JURADO», 2025-01-14, expediente 157/2021,
    procedimiento «Elecciones», categoría «Anuncios»:
    https://canena.sedelectronica.es/preview-document/c86dc69b-4b95-463d-bda8-d79d7b1a8233

La sede muestra los avisos expuestos, pero no ofrece un archivo público del
tablón en las páginas revisadas. Por eso la lectura completa se refiere a los
avisos actualmente expuestos y no afirma cobertura histórica. La página
municipal «Bandos Municipales» responde HTTP 200, pero solo muestra el título y
no expone bandos ni un archivo: https://canena.es/bandos-municipales/ . La
página municipal de empleo mantiene enlaces a documentación de bolsas de empleo
y remite a la sede para el expediente completo:
https://canena.es/empleo/ . Es una página informativa, no un listado adicional
de avisos del tablón. Se revisó también el portal de transparencia
https://canena.sedelectronica.es/transparency ; es un catálogo de documentos
por obligaciones de transparencia, no un tablón de anuncios. El enlace
«ANUNCIO» dentro de su categoría de Urbanismo conduce a una ficha documental
(creada 2026-04-17), no a otro listado de avisos:
https://canena.sedelectronica.es/preview-document/97fa9434-7148-4d4d-8603-4c5f2dd06a28 .

El Boletín Oficial de la Provincia de Jaén publica anuncios municipales en
fascículos generales, por ejemplo https://bop.dipujaen.es/bop/ . No se incorpora
el BOP general ni la Plataforma de Contratación del Sector Público como feeds
municipales: la sede los enlaza como servicios independientes, y no se encontró
un archivo dedicado de Canena en ellos. Se dejan como enlaces de consulta y no
se declara incompleto el tablón por su omisión.

## Planeamiento y otros pasos

La sede contiene una categoría del catálogo de trámites llamada «Urbanismo» y
el portal de transparencia contiene documentos de esa obligación; no se verificó
un inventario público de expedientes de planeamiento con registros de proyectos
municipales. `proyectos.enabled` queda en `false`; no se fabrican actuaciones,
fechas o geometrías. `licencias.enabled` y `schedule.enabled` quedan en `false`,
y `geocode.jitter_missing` en `false`.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_canena`
ejecuta dos pruebas: preservación de un aviso no urbanístico y lectura con
paginación simulada, incluyendo deduplicación. La página viva tenía una sola
página; la prueba cubre el comportamiento de paginación del lector compartido.
