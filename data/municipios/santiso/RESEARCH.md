# Santiso — fuentes y cobertura

## Tablón municipal

- Fuente principal: [Taboleiro de anuncios de la sede electrónica](https://santiso.sedelectronica.gal/board/), plataforma esPublico Gestiona. Se usa `municipio.gestiona_board.read_board`; el manifest fija `anuncios.enabled: true` y la URL oficial del tablón.
- Verificación de sede y navegación: [Inicio de la sede](https://santiso.sedelectronica.gal/info.0). El inicio enlaza el mismo tablón. La página [Portal de transparencia](https://santiso.sedelectronica.gal/transparency) no publica otro listado de avisos.
- El enlace “Arquivo” del menú del inicio dirige a una pantalla de identificación electrónica y no ofrece un archivo público de anuncios. No se encontró un archivo público de avisos separado del tablón.
- No se añadió el BOP general de A Coruña ni el perfil independiente de contratación del Estado: son publicaciones/servicios generales y no un espejo municipal dedicado. El [BOP de A Coruña](https://bop.dacoruna.gal/bopportal/) y el [Perfil do Contratante](https://contrataciondelestado.es/) son referencias útiles para sus respectivas publicaciones, fuera del alcance de este tablón.

## Captura en vivo

Ejecución solicitada: `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`. El 2026-12-06 la lectura terminó con `status: ok`, 3 registros, 0 clics y `truncated: false` (`complete: true`). Se visitó una página del tablón; no había enlace de paginación en la respuesta. Se conservaron la respuesta de esa página y las páginas de inicio y planeamiento en `evidence/`, además de `anuncios.jsonl` y `anuncios_state.json`.

| Avisos capturados | Categoría original | Procedimiento | Expediente | Fecha de publicación |
| --- | --- | --- | --- | --- |
| `DECRETO 2026-0105 [Resolución de Alcaldía aprobando a Lista definitiva de admitidos e excluídos]` | Emprego Público | Seleccións de Persoal e Provisións de Postos | 181/2026 | 2026-04-10 |
| `BASES PEL` | Emprego Público | Seleccións de Persoal e Provisións de Postos | 181/2026 | 2026-03-30 |
| `DECRETO 2025-0160 [RESOLUCIÓN DE ALCALDÍA]` | Anuncios | Contratacións Patrimoniais | 693/2024 | 2025-08-05 |

La sede documenta título, expediente, procedimiento, categoría, descripción y fecha de publicación para las tres filas. Los registros enlazan al `preview-document` oficial de cada documento. No se encontró fecha de fin de exposición ni otra fecha en las celdas capturadas.

## Planeamiento

- La página oficial [PXOM de Santiso](https://santiso.gal/xestion-administracion/pxom/) enlaza el [inventario SIOTUGA de la Xunta](https://siotuga.xunta.gal/siotuga/inventario). Se deja `proyectos.enabled: true` y el adaptador registra el PXOM municipal enlazado, sin inventar geometrías.
- La documentación oficial consultada es la [orden de aprobación definitiva del PXOM](https://siotuga.xunta.gal/siotuga/documentos/urbanismo/SANTISO/documents/27922no001.pdf), fechada 2014-11-21 y publicada en el DOG el 2014-12-09. El inventario regional es el feed de planeamiento; la página municipal sirve como vínculo verificable del instrumento de Santiso.

La página municipal [Emprego Público](https://santiso.gal/emprego/emprego-publico/) y [Últimas Novas](https://santiso.gal/novas/) son enlaces útiles del sitio oficial. Son secciones editoriales, no un segundo tablón/gazeta municipal; el registro de anuncios se basa en el tablón oficial de la sede y conserva las categorías originales sin filtrar. No se reporta el tablón incompleto por no incorporar el BOP general o el portal de contratación independiente.

## Límites verificados

La lectura completa describe todas las filas que el tablón expuso durante la captura, no avisos retirados anteriormente. No se ofreció un archivo público de avisos. No hubo páginas fallidas, límites ni ciclos en esta lectura; por ello `truncated` quedó en falso. Los listados provinciales generales y la contratación independiente quedan fuera según el alcance municipal definido.
