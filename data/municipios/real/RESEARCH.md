# Real (46212): investigación de fuentes

## Tablón municipal

- Fuente oficial configurada: [Tablón de anuncios de la sede electrónica](https://real.sedelectronica.es/board/).
- La sede identifica públicamente su plataforma como Gestiona y enlaza el mismo Tablón de anuncios desde la navegación principal. Se utiliza `municipio.gestiona_board.read_board`; no se aplica filtro por tema, categoría ni fecha.
- Se consultó la portada informativa [Sede Electrónica de Real](https://real.sedelectronica.es/info.0), cuyo acceso al tablón apunta a `/board/`. El listado consultado contiene una sola página expuesta, sin control «Mostrar más», paginación ni enlace a archivo histórico. No se encontró un archivo público separado en la navegación revisada.
- Captura en vivo: **3 avisos**, **1 página**, **0 clics de paginación**, sin errores, `truncated=false` y `complete=true`. Los tres documentos tuvieron URL de vista previa y expediente, procedimiento, categoría, descripción y fecha de publicación documentados por el tablón. Fechas registradas: `2026-11-25`, `2026-11-18` y `2026-11-07`; no se publicó fecha de fin. Categorías originales: «Ayudas y Subvenciones» y «Empleo Público» (dos avisos). Se conservaron todos como pendientes de clasificación.
- El expediente capturado incluye [evidence/anuncios.jsonl](../../../evidence/anuncios.jsonl), [evidence/anuncios_state.json](../../../evidence/anuncios_state.json) y el HTML original [evidence/real-board-first-page.html](../../../evidence/real-board-first-page.html).
- Un tablero de lectura completa confirma únicamente los avisos que expone en este momento; no se encontró una interfaz de publicaciones históricas. No se pudo confirmar si avisos retirados siguen accesibles desde otra ruta no enlazada.

## Fuentes relacionadas y alcance

- La sede muestra «Perfil de contratante» y la consulta del [Boletín Oficial de la Provincia de Valencia](https://bop.dival.es/) es otra fuente provincial general. Ninguna se incorpora: no son un archivo dedicado del tablón municipal. Se mencionan como accesos útiles; su omisión no se considera un fallo de la captura municipal.
- El directorio oficial autonómico [Entidades Locales de la Comunitat Valenciana](https://www.entidadeslocales.gva.es/index.php?Itemid=9&id=46212&lang=es&option=com_reglocal_entloc&task=muestraEntidad&tipo=1) confirma el municipio, el código INE 46212 y la sede enlazada.

## Planeamiento y resto de salidas

- No se verificó un inventario municipal público de planeamiento/proyectos que exponga publicaciones o expedientes de forma fiable. Por ello `proyectos.enabled=false`; la cobertura de planeamiento queda limitada a los anuncios que el tablón municipal publique. No se infieren fechas ni geometrías.
- `licencias.enabled=false`, `schedule.enabled=false` y `geocode.jitter_missing=false` según alcance solicitado.
