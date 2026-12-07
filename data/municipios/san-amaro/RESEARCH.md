# San Amaro: fuentes y captura

## Tablón municipal

- Fuente principal: [Taboleiro de anuncios de la sede electrónica oficial](https://sanamaro.sedelectronica.gal/board/).
- Plataforma: Gestiona esPublico. Se configura el lector compartido (`anuncios.enabled: true`) porque la tabla expone el mismo formato de filas y paginación Wicket que reconoce `municipio.gestiona_board`.
- La tabla presenta los campos Documento, Expediente, Procedemento, Categoría, Descrición y Data de Publicación. Los enlaces de documento incluyen UUID y URL pública `preview-document`.
- En la lectura del 7 de diciembre de 2026 se visitó una página inicial, con 2 filas, 0 peticiones «Mostrar máis» y `truncated=false`. No se ofreció control de archivo histórico ni paginación adicional en esta lectura. No se filtraron anuncios por asunto ni categoría.
- Captura local: `evidence/anuncios.jsonl` (2 anuncios, ambos `clase: pendiente`) y `evidence/anuncios_state.json` (`complete: true`). Fechas ISO y metadatos documentados:

  | Título | Publicación | Expediente | Procedimiento | Categoría |
  | --- | --- | --- | --- | --- |
  | Censo pechado 01.10.2026 | 2026-11-16 | 69/2026 | Padrón Municipal de Habitantes | Anuncios |
  | LISTA DEFINITIVA CANDIDATOS A JURADO | 2024-12-27 | 286/2024 | Procedemento Xenérico | Anuncios |

- Se comprobó la portada (`/` y `/info`) y respondió con una redirección circular en el acceso directo utilizado. No impide la consulta directa del tablón. La página `/transparency` es el portal general de transparencia, no un listado específico de anuncios; no se fusionó como un segundo tablón.
- No se encontró un archivo histórico público separado del tablón. La propia sede identifica el enlace `/board` como «Taboleiro de anuncios». El sitio no oficial [concellodesanamaro.wordpress.com](https://concellodesanamaro.wordpress.com/) mantiene una sección de boletines, pero no es una publicación oficial del Concello y no se toma como fuente de captura.
- El [BOP de Ourense](https://bop.depourense.es/) y el perfil independiente de contratación son fuentes provinciales o de contratación, no espejos dedicados del tablón municipal; quedan fuera del conjunto de anuncios. El BOP es útil como referencia de publicaciones legales y anuncios municipales publicados allí.

## Planeamiento / proyectos

- Fuente oficial verificada: [Inventario de expedientes de información pública urbanística de la Xunta](https://vivendaeinfraestruturas.xunta.gal/transparencia/procedementos-informacion-publica/urbanismo-territorio). La página contiene el registro específico «Plan básico municipal do Concello de San Amaro (Ourense)», enlaza su anuncio oficial del [DOG de 2025-10-16](https://www.xunta.gal/dog/Publicados/2025/20251016/AnuncioG0765-031025-0002_gl.html) y su [documentación](https://descargas.xunta.es/d9862627-d09e-409b-a6df-32300ff74c021760596668258).
- La lectura local de la ficha generó 1 proyecto en `evidence/proyectos.jsonl`: fase de aprobación inicial / información pública, publicación 2025-10-16. No se asignaron coordenadas ni geometría porque la ficha y sus enlaces no aportan geometría verificada para esta captura (`publication_ready=false`).
- El DOG referido es un anuncio autonómico sobre un instrumento de planeamiento municipal, no se incorporó al tablón de anuncios. Se conserva aquí como feed de planeamiento en el archivo normal de proyectos.

## Cobertura y pruebas

- Páginas públicas consultadas para la captura: una página del tablón municipal y una página del inventario de planeamiento de la Xunta; la primera no requirió peticiones de paginación. Se verificaron también la ruta general de transparencia y la respuesta fallida de la portada municipal.
- El registro de anuncios conserva URL pública del documento, UUID, título, expediente, procedimiento, categoría, descripción y fecha cuando la fuente la muestra. No se inventan fechas ni geometrías.
- `python -m unittest municipio.test_san_amaro` pasa. Las pruebas incluyen un aviso no urbanístico y paginación Wicket simulada con dos páginas adicionales, además del parser de la ficha oficial de planeamiento.
- La captura es una instantánea del tablón accesible en la fecha indicada. La sede puede retirar o renovar sus anuncios; la ausencia de archivo histórico explícito limita la recuperación de avisos ya retirados.
