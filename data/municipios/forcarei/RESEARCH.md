# Forcarei: investigación de fuentes y captura

## Tablón oficial municipal

- Fuente principal: [Taboleiro de anuncios da sede electrónica](https://forcarei.sedelectronica.gal/board/).
- Plataforma: eSPublico, con listado público paginado mediante el botón **Máis** (Wicket/AJAX). La primera página muestra diez filas y la lectura sigue las páginas sucesivas hasta que desaparece el control.
- Campos visibles: documento/título, expediente, procedimiento, categoría original, descripción, fecha de publicación y enlace de vista previa del documento. Los datos no expuestos quedan vacíos. La fecha de fin no se muestra en las filas consultadas.
- La sede muestra todos los tipos de anuncio y no ofrece filtro de categoría por defecto en el listado consultado. El lector conserva cada registro sin filtrar.
- El antiguo [Taboleiro de Anuncios Municipal](https://www.adminmyweb.es/forcarei2/contenido/eventos.asp?cat=9) declara que el tablón fue trasladado a la sede electrónica. No se observó en él un archivo accesible que complete al tablón actual.
- La página inicial de la sede enlaza al [perfil de contratante en Contratos de Galicia](https://www.contratosdegalicia.gal/consultaOrganismo.jsp?lang=gl&ID=800&N=330&OR=330); es un servicio de contratación separado y no se incorpora al tablón municipal. Tampoco se incorporan las ediciones generales del BOPPO.

## Captura de verificación

Captura pública ejecutada por `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/` el 2026-12-05T23:44:32Z.

- Feed leído: `https://forcarei.sedelectronica.gal/board/`.
- Páginas visitadas: 3 (una inicial y dos peticiones AJAX «Máis»); `clicks=2`, `truncated=false`, estado `complete=true`.
- Resultado: 25 anuncios, 25 IDs únicos; todos tienen fecha de publicación, expediente, procedimiento, categoría, descripción y URL oficial de vista previa. Fechas de publicación observadas: 2023-08-01 a 2026-11-23. Las categorías originales se conservan: Órganos de goberno (11), Anuncios (10), Emprego Público (1), Orzamento (1), Axudas e Subvencións (1), Ordenanzas e regulamentos (1). La vista previa enlaza el documento oficial; sus PDF se muestran en un visor embebido y la URL de PDF examinada no admite acceso público directo (HTTP 403), así que no se inventa ni guarda una URL de descarga no accesible.
- Cobertura: lectura completa de las páginas que expone el tablón en esta captura, sin filtro temático. La sede no expone en este listado un filtro/archivo histórico independiente; no se puede afirmar que incluya anuncios retirados anteriormente. El tablón antiguo municipal remite a la sede. No se incluyen feeds provinciales generales ni el servicio de contratación independiente.

## Planeamiento y otros registros

No se verificó un feed municipal de expedientes de planeamiento o proyectos. La página municipal de noticias y el inventario de ordenanzas no acreditan un listado fiable de expedientes urbanísticos. Por ello `proyectos.enabled` permanece desactivado. No se encontró un registro fiable de licencias concedidas; licencias y agenda también permanecen desactivadas.
