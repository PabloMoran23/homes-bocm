# Villamiel de Toledo — INE 45189

Investigación y captura: 6 de diciembre de 2026.

## Fuentes de anuncios

La sede electrónica municipal publica su **Tablón de anuncios** en Gestiona:
https://villamieldetoledo.sedelectronica.es/board/

La captura usa el lector compartido `municipio.gestiona_board`, que conserva
todos los anuncios de la lista sin filtros temáticos. La sede oficial también
presenta esta sección en su portada:
https://villamieldetoledo.sedelectronica.es/info.0

La lectura pública realizada obtuvo HTTP 200. La lista entregó 2 avisos en una
página; no mostró control «Mostrar más» ni una opción de archivo o histórico.
La captura local de `anuncios_runner.update` guardó 2 avisos, con estado
completo, 0 clics de paginación y sin error. Las fechas explícitas de
publicación fueron 2026-12-02 y 2026-10-13. El tablón proporcionó título,
categoría, procedimiento, descripción, expediente y enlace de vista previa del
documento. Ambos registros indican «Procedimiento Genérico» y tienen
expediente. Las categorías originales son «Ayudas y Subvenciones» y
«Anuncios»; sus descripciones son «Resolucion definitiva subvencion libros
2026-2027» y «Decreto de servicios mínimos de la huelga general del 11 de
noviembre de 2026». No se mostró fecha de fin. Se incluyó el anuncio de
servicios mínimos de huelga, fuera de urbanismo, como comprobación de captura
no filtrada.

La web municipal mantiene además estas páginas sectoriales oficiales:

- Bandos: https://www.villamieldetoledo.com/bandos/
- Ordenanzas: https://www.villamieldetoledo.com/ordenanzas/
- Plenos: https://www.villamieldetoledo.com/plenos/
- Boletines informativos (archivo visible desde 2011 a 2015): https://www.villamieldetoledo.com/boletines-villamiel/
- Noticias municipales: https://www.villamieldetoledo.com/noticias/

Las solicitudes públicas directas a Bandos, Ordenanzas y Plenos respondieron
HTTP 403; por ello no se pudo verificar si esas páginas tienen avisos vigentes
que no estén reflejados en la sede. Como alternativas oficiales accesibles se
comprobaron la portada de la web y la sede Gestiona. La sección de Boletines se
identifica como boletines informativos históricos, no como una gaceta municipal
oficial. Noticias es una sección general de actualidad y no un tablón o gaceta.
El Boletín Oficial de la Provincia de Toledo es una publicación provincial
general, no un espejo municipal dedicado, y no se incorpora a esta captura.

## Planeamiento y alcance

No se localizó un inventario municipal fiable de instrumentos o expedientes de
planeamiento que sirva como feed de proyectos. Por ello `proyectos.enabled` y
`licencias.enabled` están desactivados. La sede podría recibir anuncios
urbanísticos en el futuro y se capturan igualmente por el tablón general.
`schedule.enabled` y `geocode.jitter_missing` permanecen desactivados.

## Verificación

- `python -m unittest municipio.test_villamiel_de_toledo`: 2 pruebas correctas.
- Captura en vivo mediante `municipio.anuncios_runner.update`, con
  `manifest._output_dir` apuntando a `evidence/`: 2 avisos, estado completo,
  página única.
