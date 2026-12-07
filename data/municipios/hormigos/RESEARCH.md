# Hormigos: fuentes y captura

## Tablón municipal

- Tablón oficial Gestiona: <https://hormigos.sedelectronica.es/board/>.
- La web municipal oficial identifica los avisos como recogidos en la sede y enlaza su tablón: <https://www.ayuntamientohormigos.es/>.
- Se utiliza el lector compartido `municipio.gestiona_board.read_board`; el tablón es una sede Gestiona y no se necesita un lector municipal propio.
- Captura en vivo de 2026-12-06: 2 avisos, 0 clics de paginación, `truncated=false`. Se visitó una página del tablón. La página ofreció los avisos visibles y no mostró control «Mostrar más».
- Los dos registros incluían fecha de publicación, expediente, procedimiento, categoría, descripción y enlace al documento. Las fechas publicadas eran `2026-12-04` y `2026-08-31`. Uno es un anuncio de modificación presupuestaria y otro es un bando del programa de comida a domicilio; se conservaron ambos sin filtro temático.
- La sede indica «Tablón de anuncios» en su portada, además de exponer el tablón en `/board/`. La portada municipal dirige a esa misma fuente. No se encontró un archivo histórico municipal adicional ni un tablón municipal dedicado en la Diputación; el BOP de Toledo es un boletín provincial general y queda fuera de esta captura.
- Evidencia local de la ejecución: `evidence/anuncios.jsonl`, `evidence/anuncios_state.json`, `evidence/hormigos-board.html` y `evidence/hormigos-home.html`.

## Planeamiento y otras fuentes

- La página oficial de delegaciones asigna Obras, Infraestructuras y Urbanismo, pero no ofrece un inventario de proyectos: <https://www.ayuntamientohormigos.es/delegaciones>.
- El catálogo de la sede ofrece solicitudes de certificados e informes urbanísticos y licencias/autorizaciones; son trámites de solicitud, no un registro público fiable de proyectos o instrumentos aprobados: <https://hormigos.sedelectronica.es/info.0>.
- Por ello `proyectos.enabled=false`. No se reporta el BOP general provincial ni el perfil general de contratación como lagunas del tablón municipal. Licencias y calendario permanecen desactivados.

## Cobertura y limitaciones

La captura cubre los avisos expuestos actualmente en el tablón Gestiona y su espejo/enlace municipal. No incorpora publicaciones pasadas ya retiradas del tablón, pues no se encontró un archivo municipal verificable. No se detectaron páginas adicionales ni fallos en la lectura en vivo.
