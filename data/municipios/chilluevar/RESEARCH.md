# Chilluévar: investigación de fuentes

## Tablón oficial y cobertura

- Tablón municipal de la sede electrónica Gestiona: <https://chilluevar.sedelectronica.es/board/>. Consultado directamente y leído mediante `municipio.gestiona_board.read_board`; el lector compartido realiza la paginación Wicket «Mostrar más» cuando está presente.
- Inicio de la sede: <https://chilluevar.sedelectronica.es/info.0>. Enlaza al mismo tablón. Su opción «Archivo» conduce al catálogo de trámites y a la solicitud de consulta de fondos del archivo municipal, no a un archivo histórico de anuncios.
- El tablón en vivo del 2026-12-06 entregó 9 avisos, 0 clics de paginación y `truncated=false`. Se conservan todos los avisos devueltos, sin filtrar por materia o fecha. Entre los tipos visibles hay empleo, subvenciones, bandos y otros anuncios. Las fechas explícitas de publicación capturadas van del 2026-07-16 al 2026-11-19; el tablón entrega procedimiento, categoría, expediente, descripción y enlace de vista previa, pero no una fecha fin para estos registros. Las vistas previas ofrecen «Descargar una copia»; el lector compartido conserva la URL de vista previa oficial como `url`.
- El enlace heredado del portal de transparencia a `https://pst.chilluevar.es/moad/Gtablon_web-moad/bandejaAnunciosPT.htm` redirige al inicio de la sede electrónica actual. No se pudo confirmar un archivo público separado allí. No se halló un tablón municipal dedicado adicional alojado por la Diputación; las páginas del BOP general y las plataformas de contratación independientes quedan fuera de esta captura por alcance.

## Planeamiento y otros recursos

- El BOJA conserva la publicación oficial de la modificación del PGOU de Chilluévar, expediente 10-075-08: <https://www.juntadeandalucia.es/boja/2008/153/29>. Es una publicación histórica individual, no un feed fiable de novedades ni un inventario municipal vigente; por ello `proyectos.enabled` permanece `false`.
- La resolución ambiental de planeamiento en el portal de la Junta es consultable en <https://www.juntadeandalucia.es/medioambiente/daepu/resolucions/5967%3Bjsessionid%3DF3DDE38EB6B3A3C704C99317E66932B7>, pero tampoco se verificó como un feed integral de planeamiento vigente.
- El BOP de Jaén ofrece su hemeroteca general en <https://www.dipujaen.es/conoce-diputacion/areas-organismos-empresas/ieg/biblioteca/bibliotecadigital_2024/bop-historico.html>. Se menciona como referencia provincial; no se mezcla con el tablón municipal.

## Captura y límites observados

La captura local de `municipio.anuncios_runner.update` se guarda en `evidence/` (`anuncios.jsonl` y `anuncios_state.json`). La ejecución de referencia leyó 9 avisos, completó sin truncamiento y preservó sus URLs oficiales. Se consultó `/board/` y se confirmó desde `/info.0` el enlace al mismo tablón; la sede ofreció una página en esta lectura y el lector está preparado para seguir páginas adicionales. El área «Archivo» de la sede no ofrece un archivo de anuncios expuesto. No se integraron fuentes generales provinciales, de contratación o de boletines de otras administraciones.
