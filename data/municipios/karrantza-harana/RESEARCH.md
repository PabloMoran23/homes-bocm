# Karrantza Harana / Valle de Carranza: fuentes y captura

## Tablón municipal

- Fuente de captura: [Anuncios, bandos y edictos](https://www.karrantza.org/es-ES/Ayuntamiento/Bandos/Paginas/default.aspx).
- Archivo paginado: `https://www.karrantza.org/es-ES/Ayuntamiento/Bandos/Paginas/default.aspx?page=1` hasta `...?page=31`.
- La página muestra el total de resultados y 10 fichas por página (3 en la última). En la captura del 2026-12-06 informó 303 resultados.
- Captura en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: 303 avisos, 303 IDs y URLs únicos, 31 páginas visitadas (30 cambios de página), `truncated=false`, `complete=true`.
- La lista enlaza un PDF municipal por aviso. Se conservan el título enlazado, URL oficial del PDF, nombre de archivo, URL de la página de archivo y adjunto. La lista no expone fechas de publicación/fin, expediente, descripción, procedimiento ni una categoría individual; no se asignaron valores. 249 nombres de archivo contienen una secuencia `YYYYMMDD`, pero la fuente no la etiqueta como fecha de publicación y no se convirtió en fecha del aviso.
- Las publicaciones de empleo, ordenanzas, avisos de servicios y demás materias se mantienen sin filtros. La página es el archivo municipal general de anuncios, bandos y edictos; el lector sigue su contador y valida cada página.

## Otras páginas oficiales revisadas

- [Noticias municipales](https://www.karrantza.org/es-ES/Noticias/Paginas/default.aspx) ofrece un archivo general de noticias (la página observada indicaba 440 entradas). Mezcla avisos ya enlazados desde el tablón con noticias generales, como agenda y festivales; no es otro tablón o boletín de publicaciones oficiales, así que no se agregaron noticias generales como avisos.
- Las secciones de [empleo](https://www.karrantza.org/es-ES/Ayuntamiento/Trabajo/Paginas/default.aspx), [ordenanzas](https://www.karrantza.org/es-ES/Ayuntamiento/Ordenanzas/Paginas/default.aspx), [subvenciones](https://www.karrantza.org/es-ES/Ayuntamiento/Subvenciones/Paginas/default.aspx) y [urbanismo](https://www.karrantza.org/es-ES/Ayuntamiento/Urbanismo/Paginas/default.aspx) son páginas temáticas/documentales; el listado de anuncios y edictos es el archivo común. El perfil del contratante es un servicio de contratación separado y no se incorporó como otro feed.
- `https://karrantza.sedelectronica.es/board/` respondió “Sede Electrónica Indeterminada”. La web municipal oficial enlaza y sirve su propio archivo público en `www.karrantza.org`; se usó esa alternativa oficial accesible, por lo que este endpoint no deja una brecha en la captura.
- No se identificó un tablón municipal o archivo de edictos dedicado alojado por la Diputación. El Boletín Oficial de Bizkaia general no se trata como un tablón municipal. Las referencias al BOB en publicaciones municipales no hacen que el boletín general sea una fuente de captura adicional.

## Planeamiento y proyectos

- La página municipal de [PGOU](https://www.karrantza.org/es-ES/Ayuntamiento/Urbanismo/Paginas/PGOU.aspx) enlaza siete secciones documentales: participación previa, información, pre-avance, inicio, participación sobre el pre-avance, avance y resumen ejecutivo del avance. Se revisó cada una. Se conserva un registro de proyecto para el PGOU con esos siete enlaces como documentos; no se infirió fecha de aprobación/publicación ni geometría.
- Las páginas de documentación gráfica/escrita consultadas incluyen archivos paginados: el documento de información muestra 111 archivos (12 páginas de 10); el avance, 69 en siete páginas; y su resumen ejecutivo, 12 en dos páginas. El registro de proyecto enlaza las páginas de fase, no convierte cada plano en un proyecto separado.
- La página general de urbanismo enlaza también una lista de obras municipales con documentos, varios identificados en el propio material como obras de años anteriores. No se trató como feed de nuevos expedientes de planeamiento.
- Se revisó el conjunto de datos oficial de la Diputación [Planeamiento urbanístico - Karrantza Harana/Valle de Carranza](https://www.opendatabizkaia.eus/es/catalogo/planeamiento-urbanistico-karrantza). Incluye estadísticas agregadas del planeamiento y datos globales por periodo (incluido 2023–2026), con frecuencia trimestral; la ficha explica que tiene carácter orientativo y que los documentos normativos vinculantes obran en archivos administrativos.
- Ese conjunto de datos agregado no se convirtió en expedientes. El feed de proyecto es el PGOU municipal; no se encontró una lista fiable de proyectos urbanísticos individuales con geometría verificable. La captura de anuncios sigue siendo independiente.

## Resultado y límites observados

La lectura en vivo terminó sin errores, devolvió avisos y cubrió las 303 fichas anunciadas por el archivo en las 31 páginas observadas. No se aplicaron filtros por tema, palabra clave ni fecha. No se obtuvieron fechas publicadas ni metadatos de expediente/categoría/procedimiento separados en el tablón; los PDF originales quedan enlazados para consulta. El registro de proyecto representa el PGOU documental enlazado por la web municipal, sin fecha de aprobación/publicación ni geometría verificable. El endpoint Gestiona indeterminado no se usa porque la página oficial municipal ofrece un archivo alternativo accesible.
