# El Casar de Escalona — INE 45040

## Fuentes oficiales y alcance

- Tablón municipal actual: https://elcasardeescalona.sedelectronica.es/board/
  Gestiona. La sede identifica al Ayuntamiento y muestra los mismos avisos en su
  portada: https://elcasardeescalona.sedelectronica.es/ . Esta vista de portada
  es una duplicación/resumen del tablón, no una fuente adicional.
- La lectura pública de `/board/` devolvió HTTP 200 y dos filas con campos de
  documento, expediente, procedimiento, categoría, descripción y fecha de
  publicación. La página no ofrece botón de paginación, enlace de archivo ni
  listado histórico. El lector compartido no detectó páginas adicionales.
- No se encontró una réplica municipal dedicada alojada por la Diputación de
  Toledo. El Boletín Oficial de la Provincia de Toledo es una gaceta provincial
  general, no un espejo exclusivo del tablón municipal, por lo que queda fuera
  de esta captura. Enlace útil: https://bop.diputoledo.es/webEbop/ . El perfil
  de contratante aparece como servicio separado y no es una lista del tablón.

La captura incluye todas las filas visibles sin filtros temáticos. La ausencia
de archivo implica cobertura de avisos actualmente expuestos, no un histórico de
avisos retirados. La ejecución comprobada el 2026-12-06 recogió:

- Feed consultado: `https://elcasardeescalona.sedelectronica.es/board/`;
  1 página inicial visitada, 0 llamadas de paginación, 2 avisos, lectura completa
  de la lista publicada. La respuesta fue HTTP 200. La evidencia HTML de esa
  página y los ficheros JSONL/estado se conservan en `evidence/`.
- Metadatos de ambas filas: documento/título, expediente, procedimiento,
  categoría, descripción y fecha de publicación. Fechas de publicación visibles:
  `2026-12-02` y `2026-09-07`. No se mostraron fechas de fin.

1. `Censo Residentes Elecciones Municipales 2027` — procedimiento `Elecciones`,
   categoría original `Anuncios`, expediente `1523/2026`, publicación
   `2026-12-02`, documento:
   https://elcasardeescalona.sedelectronica.es/preview-document/c9a00642-af5b-45a2-8d01-4ca6dd8cac9b
2. `Información Pública de Cánones.xsig_csv (1)` — procedimiento
   `Procedimiento Genérico`, categoría original `Anuncios`, expediente
   `1/2026`, publicación `2026-09-07`, descripción `Canon de Regulación del
   Alberche. Año 2027 - Confederación Hidrográfica del Tajo`, documento:
   https://elcasardeescalona.sedelectronica.es/preview-document/c05024ce-97d0-416d-82a7-6b5434693a85

No se mostraron fechas de fin ni vínculos separados de adjuntos en las filas.
Las URLs de vista previa del documento se conservan como enlaces de fuente. La
captura no inspecciona el contenido de documentos ni deduce metadatos que no
aparecen en el tablón.

## Planeamiento y otros ámbitos

No se verificó un registro público municipal de instrumentos de planeamiento ni
un feed de proyectos urbanísticos con elementos individualizados; por ello
`proyectos.enabled` y `licencias.enabled` están desactivados. Los avisos que
mencionen urbanismo seguirán incluidos en la captura general del tablón. No se
crean coordenadas ni geometrías. `schedule.enabled` y
`geocode.jitter_missing` permanecen desactivados.

## Validación y evidencia

- Pruebas deterministas: `python -m unittest municipio.test_el_casar_de_escalona`;
  cubren el aviso electoral no urbanístico, preservación de categoría/procedimiento
  y paginación simulada mediante el lector compartido.
- Captura en vivo: `municipio.anuncios_runner.update` con `manifest._output_dir`
  apuntando a `evidence/`. `anuncios_state.json` registra la URL, las páginas
  adicionales (clicks), el total de filas y estado completo. Los ficheros
  resultantes de la captura se conservan bajo el directorio local `evidence/`.
