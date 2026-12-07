# Benirredrà (46066)

## Anuncios

- Fuente capturada: [tablón oficial de la Seu Electrònica](https://benirredra.sedelectronica.es/board/), una sede Gestiona de `benirredra.sedelectronica.es`. La portada oficial de la sede presenta también la sección «Tauler d'anuncis» y enlaza con este tablón.
- Lector: `municipio.gestiona_board.read_board`, compartido; captura el tablón sin filtrar por materias y sigue el botón AJAX «Mostrar más» hasta el final o hasta el límite/error del lector.
- Fuentes alternativas revisadas: la web municipal [Benirredra.org](https://benirredra.org/) enlaza la sede como su Seu Electrònica. No se encontró un tablón municipal dedicado adicional ni un archivo público independiente. Las páginas de anuncios del BOP de València son publicaciones provinciales generales, no otro tablón municipal, por lo que quedan fuera de esta captura.
- Captura viva con `municipio.anuncios_runner.update`: 1 anuncio; 0 clics/páginas adicionales solicitadas; `truncated=false` y estado completo. La respuesta actual del tablón incluye una fila y no muestra control «Mostrar más».
- Metadata disponible en la fila observada: ID del documento Gestiona `5abdef4b-9af7-4789-ace3-3451a50f2233`, título «DECRETO 2026-0478 [RESOLUCIÓN CONCESIÓN AYUDAS]», expediente `369/2026`, procedimiento «Concessió de Subvencions», categoría «Ajudes i Subvencions», descripción «RESOLUCIÓN CONCESIÓN AYUDAS EDUCACIÓN CURSO 2026-2027» y fecha de publicación `2026-12-03`; sin fecha de fin ni adjuntos indicados en las celdas del listado. El documento se enlaza en su vista previa oficial.
- Evidencia local del JSONL y el estado de la captura: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Planeamiento y otros registros

- La web municipal publica una página de [Urbanisme](https://benirredra.org/urbanisme/) con enlaces a las Normes Subsidiàries y varias modificaciones en PDF. Es un catálogo documental de planeamiento, no un feed de expedientes activos publicados; no se transforma en expedientes nuevos.
- La página municipal [Pla General Estructural i Pla d’Ordenació Detallada](https://benirredra.org/pla-general-estructural-i-pla-dordenacio-detallada-incial/) identifica una versión preliminar publicada el `2024-03-10`, pero el enlace de archivos conduce a `https://www.benirredraparticipa.es/plapgepod`, que respondió HTTP 404 en la consulta. Sin documentos accesibles que permitan verificar un feed, `proyectos.enabled=false`.
- Licencias y agenda se mantienen desactivadas; no se ha verificado un registro público para capturarlas. `geocode.jitter_missing=false`.

## Cobertura y pruebas

- Se recorrieron la portada y el tablón de la sede, además de las páginas municipales de Urbanisme y PGE/POD y el destino del archivo enlazado.
- Cobertura de anuncios: todos los registros que el tablón público vigente expone en la respuesta viva. No se encontró interfaz de archivo. El listado puede cambiar al actualizarse la sede; cualquier fallo o límite de paginación del lector común marca la captura como truncada.
- Pruebas deterministas: `python -m unittest municipio.test_benirredra`; incluyen un anuncio no urbanístico y lectura de dos páginas simuladas con el contrato del lector Gestiona.
