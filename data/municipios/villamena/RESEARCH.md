# Investigación de fuentes: Villamena (18908)

## Tablón y archivo municipal

- Fuente activa: [Tablón de anuncios de la Sede Electrónica de Villamena](https://villamena.sedelectronica.es/board/), plataforma Gestiona. Se comprobó el 7 de diciembre de 2026; el listado devolvió 4 avisos y no mostró control «Mostrar más» ni paginación en la página examinada (`clicks=0`, `truncated=false`). El lector compartido conserva título, expediente, procedimiento, categoría, descripción, fecha de publicación y enlace de vista previa del documento donde están publicados.
- Archivo histórico adicional: [Tablón de anuncios y noticias del Ayuntamiento de Villamena](https://sites.google.com/site/ayuntamientovillamena/tablon-de-anuncios-y-noticias), página municipal preservada en Google Sites. El listado tiene 66 entradas fechadas entre 2013-10-01 y 2018-12-21 (meses/días tal como aparecen en la página); se incluyen todas las entradas fechadas sin filtro temático. Es una página única de listado y no expone enlaces individuales de los títulos en su HTML público actual. Por tanto, las entradas del archivo enlazan a la página de listado como fuente y no se atribuyen documentos adjuntos ausentes.
- El lector implementado devuelve la unión deduplicada del listado Gestiona y el archivo. Un error de descarga o un listado archivado vacío marca `truncated=true` para que no se retiren registros anteriores. El BOP de Granada general y el perfil de contratación estatal se identifican en la sede como enlaces separados; no se incorporan porque no son tablones municipales ni archivos dedicados a Villamena.

## Captura de referencia

La captura local se ejecutó el 7 de diciembre de 2026 con `manifest._output_dir=evidence/`. Se visitaron dos páginas/listados: una página del tablón Gestiona y una página de archivo Google Sites; el lector Gestiona hizo 0 clics porque no había control «Mostrar más». El resultado fue 70 filas únicas (4 Gestiona + 66 archivo), 70 IDs únicos, `complete=true`, `truncated=false`; las 70 fechas están documentadas. La página activa aportó las siguientes cuatro filas:

| Título | Fecha de publicación | Categoría | Procedimiento | Expediente |
| --- | --- | --- | --- | --- |
| Edicto | 2026-11-26 | Anuncios | Procedimiento Genérico | 345/2023 |
| Anunciado en el BOP Nº 222 martes 17/11/2026 | 2026-11-17 | Anuncios | Pagos | 322/2026 |
| BOJA26-197-00002-12835-01_00344065 | 2026-11-11 | Anuncios | Procedimiento Genérico | 345/2023 |
| EDICTO DE PUBLICACIÓN DE LA LISTA DEFINITIVA DE CANDIDATOS A JURADO 2025-2026 | 2025-01-21 | Anuncios | Procedimiento Genérico | 383/2024 |

La ficha del archivo histórico aporta fecha para las 66 entradas (rango ISO 2013-10-01–2018-12-21), pero no categoría o procedimiento normalizados ni enlaces individuales de documento. En las cuatro filas Gestiona la fuente publica categoría `Anuncios`; tres indican procedimiento `Procedimiento Genérico` y una `Pagos`. El expediente está disponible para las cuatro. Los enlaces de vista previa del documento se conservan desde el tablón activo.

## Planeamiento, licencias y calendario

No se encontró un feed de planeamiento municipal vigente y fiable. El archivo antiguo contiene “Aprobación provisional PGOU 2015” con fecha 2015-08-07, pero una entrada histórica aislada no ofrece estado actual ni un inventario consultable; por ello `proyectos.enabled=false`. La sede y el archivo consultados no proporcionaron un registro público de licencias concedidas, así que `licencias.enabled=false`. No se verificó un calendario público municipal de ejecución o eventos, así que `schedule.enabled=false`. Los avisos de urbanismo que sí aparezcan en tablón se conservan en anuncios, sin derivar expedientes/proyectos ni fechas de aprobación no documentadas.

## Alternativas y cobertura

La Sede enlaza por separado al [Perfil del contratante de Villamena](https://contrataciondelestado.es/wps/poc?uri=deeplink%3AperfilContratante&ubicacionOrganica=Hha%2Fc%2BCpgjk%3D) y a la [Transparencia](https://villamena.sedelectronica.es/transparency). La contratación independiente queda fuera de este tablón municipal. Las búsquedas de planeamiento encontraron publicaciones puntuales del BOP/BOJA y una copia histórica del PGOU, pero no una fuente municipal actual que permita un inventario completo. El BOP general, BOJA, BOE y otras publicaciones externas no se suman como feeds municipales.
