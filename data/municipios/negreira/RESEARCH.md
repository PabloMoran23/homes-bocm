# Negreira: fuentes y captura

## Tablón municipal oficial

- Taboleiro en galego: [https://sede.concellodenegreira.es/sxc/gl/informacion/tablon/index.html](https://sede.concellodenegreira.es/sxc/gl/informacion/tablon/index.html)
- Vista en castellano del mismo tablón: [https://sede.concellodenegreira.es/sxc/es/informacion/tablon/index.html](https://sede.concellodenegreira.es/sxc/es/informacion/tablon/index.html)
- Inicio de la sede, que enlaza al tablón y al portal de transparencia: [https://sede.concellodenegreira.es/sxc/gl/](https://sede.concellodenegreira.es/sxc/gl/)
- La sede está alojada en el servicio SXC de la Deputación da Coruña; es la sede electrónica y tablón propios del Concello de Negreira. El aviso legal del portal municipal también identifica la sede electrónica municipal.

El tablón publica avisos municipales de todos los asuntos, con tres páginas de archivo visibles (`page=1..3`). Se recorrieron las tres páginas y las 29 páginas de detalle disponibles. La variante castellana mostró los mismos conteos por página (10, 10 y 9); es el mismo tablón bilingüe y los registros coinciden por documento, por lo que la captura usa una sola representación en gallego para evitar duplicados. Cada detalle aporta, cuando existe, la categoría, fecha, título/descrición, expediente, enlaces a documentos anexos y justificantes de publicación.

La lista incluye empleo, urbanismo/reparcelación, padrón, Secretaría, bandos, cultura y avisos institucionales antiguos. No se aplican filtros de tema ni fecha. En la lectura del 2026-12-07:

- 29 avisos, de los que 29 tienen fecha explícita; intervalo: 2013-03-13 a 2026-12-02.
- 29 detalles consultados; 23 avisos contienen expediente y 16 contienen uno o más documentos anexos.
- Las categorías se preservan tal como las presenta cada aviso (incluidas las diferencias de mayúsculas y acentos). Ningún registro publica procedimiento o fecha de fin en los campos consultados.
- Resultado del lector `municipio.anuncios_runner.update`: `status=ok`, `rows=29`, `clicks=2` (las páginas 2 y 3; la página 1 no se volvió a solicitar), `truncated=false`; el estado local registra `complete=true`.
- Evidencia íntegra del runner: [`evidence/anuncios.jsonl`](../../../evidence/anuncios.jsonl) y [`evidence/anuncios_state.json`](../../../evidence/anuncios_state.json).

El portal de transparencia es un servicio enlazado desde la sede, pero no se identificó un segundo tablón municipal con anuncios públicos distinto del anterior. El archivo público ofrecido es la paginación del propio tablón. Las noticias generales del portal municipal no son un tablón oficial.

## Fuentes relacionadas que no forman parte de esta captura

- [Perfil del contratante municipal](https://concellodenegreira.gal/gl/administracion/perfil-contratante): servicio independiente de contratación; el enlace aparece en la sede. Se deja fuera de anuncios, según el alcance de esta captura.
- [Boletín Oficial da Provincia da Coruña](https://bop.dacoruna.gal/): boletín provincial general, no un espejo municipal dedicado. Se deja fuera; los anuncios del Concello que también se publiquen allí se capturan en la medida en que se publiquen en el tablón municipal.
- [SIOTUGA, ficha/documentación urbanística de Negreira](https://siotuga.xunta.gal/siotuga/documentos/urbanismo/NEGREIRA/documents/0245no101.pdf): documentación oficial del PXOM vigente. La Xunta confirma que el PXOM fue aprobado definitivamente el 1999-05-18 y publicado en el DOG el 1999-05-27; [informe de la Xunta](https://territorioeurbanismo.xunta.gal/sites/default/files/2024-07/6-Inf-Web_XCP-24-039-NEGREIRA-GAL.pdf). No es un inventario municipal continuado de nuevos expedientes/proyectos. El único anuncio urbanístico municipal detectado en el tablón es un aviso individual de reparcelación, que ya queda incluido en la captura general de anuncios. Por ello `proyectos.enabled=false`; no se fabrican geometrías o expedientes a partir del PXOM estático.

## Cobertura y límites

La lectura pública funcionó sin autenticación. No hubo errores de páginas ni de detalle, límite de páginas o repetición de resultados en el recorrido enlazado. La navegación del tablón solo expone tres páginas (29 registros), y el endpoint reutiliza la primera página para números fuera del rango; no se siguieron páginas arbitrarias. `truncated=false` describe el archivo expuesto por el tablón, no avisos retirados/no publicados ni publicaciones en el BOP general, en contratación independiente o en tablones físicos de parroquia. No se encontraron rutas públicas de archivo adicionales desde las páginas del tablón.

La captura se puede repetir con `municipio.anuncios_runner.update`; el adaptador devuelve IDs estables derivados de la URL oficial del detalle. Los avisos nuevos quedan como `pendiente` para su clasificación posterior compartida.
