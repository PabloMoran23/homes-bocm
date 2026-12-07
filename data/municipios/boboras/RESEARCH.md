# Boborás: investigación de anuncios y planeamiento

## Fuentes revisadas

- Tablón oficial de la sede electrónica Gestiona: <https://boboras.sedelectronica.es/board/>.
- Inicio y navegación de la sede: <https://boboras.sedelectronica.es/info.0>.
- Portal municipal: <https://boboras.gal/>.
- Página municipal del PXOM: <https://boboras.gal/concello/pxom/>.
- Perfil de contratante enlazado desde la sede: <https://contrataciondelestado.es/wps/portal/plataforma>. Es un servicio de contratación separado, por lo que no se incorpora al tablón municipal.

La sede identifica expresamente su plataforma como Gestiona y enlaza su tablón público en la navegación. Se configuró `anuncios.enabled: true` y la URL oficial en el manifest; el `anuncios_runner.update` usa el lector compartido `municipio.gestiona_board`. La página oficial municipal enlaza el PXOM como fuente de documentos urbanísticos. La sección «Arquivo» de la sede lleva al catálogo de trámites y ofrece «Solicitude de Consulta de Fondos do Arquivo»; no es un archivo histórico de anuncios. No se encontró un archivo de anuncios expuestos ni otra lista municipal oficial de edictos. La sección de noticias del portal municipal es una fuente de noticias, no un tablón o boletín de edictos. No se usó el BOP provincial general ni el servicio independiente de contratación como sustituto del tablón.

## Captura de anuncios

Captura pública realizada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`:

- Resultado: `status=ok`, 6 anuncios, 0 clics de paginación, `truncated=false`, estado `complete=true`.
- Páginas/listas: una página del tablón, <https://boboras.sedelectronica.es/board/>. No apareció botón «Mostrar máis» ni enlace a otra página; se conservaron todas las filas visibles.
- Metadatos de las seis filas: título, expediente, procedimiento, categoría, descripción, fecha de publicación y URL oficial `preview-document` están disponibles. No se publican fechas de fin. Todas tienen la categoría original `Anuncios`; los procedimientos son cuatro `Procedemento Xenérico`, uno `Padrón Municipal de Habitantes` y uno `Subvencións Solicitadas a Outra Administración`. La captura compartida conserva todos los anuncios y deja `clase: pendiente`.
- Fechas de publicación expresas: 2026-11-25 (2), 2026-11-13, 2026-11-11, 2026-09-23 y 2026-06-09. El lector conserva las URLs de vista previa del documento oficial; esas vistas muestran el PDF y el control para descargar una copia.
- Evidencia local: `evidence/board.html`, `evidence/home.html`, `evidence/municipal-home.html`, `evidence/first-notice-preview.html`, `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

No se detectó una brecha de páginas en la respuesta pública actual. Esta captura describe los anuncios expuestos por el tablón al momento de lectura; no afirma cobertura histórica porque la sede no ofrece un archivo público de anuncios.

## Planeamiento

La página municipal del PXOM publica un inventario oficial del Plan Xeral de Ordenación Municipal de Boborás con 36 documentos únicos (memorias, planos, normas urbanísticas, estrategia y documentos ambientales/patrimoniales). El adaptador conserva un registro de PXOM y todos esos enlaces como documentos, sin inferir fechas ni geometría. No se encontraron expedientes de planeamiento en curso. Por ello `proyectos.enabled: true` apunta a este inventario estático, distinto de la captura de anuncios. La página y la salida se guardaron como `evidence/pxom.html` y `evidence/proyectos.jsonl`.

No se verificó un registro público de licencias concedidas; `licencias.enabled: false`. `schedule.enabled: false` y `geocode.jitter_missing: false` se mantienen como requiere la tarea. No se inventan coordenadas.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_boboras` pasó 3 pruebas: aviso no urbanístico, recorrido completo de más de una página con ID estable y extracción determinista del inventario PXOM.
