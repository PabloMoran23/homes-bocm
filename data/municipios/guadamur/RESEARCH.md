# Guadamur: fuentes de anuncios y cobertura

## Fuentes oficiales consultadas

- [Tablón de anuncios de la sede electrónica](https://guadamur.sedelectronica.es/board/): sede Gestiona de Guadamur. Se lee con `municipio.gestiona_board.read_board`, que conserva documento, expediente, procedimiento, categoría, descripción y fecha publicada cuando existen, y recorre el botón «Más publicaciones» hasta el final.
- [Bandos/Anuncios del Ayuntamiento](https://www.guadamur.es/anuncios/): archivo municipal con secciones desplegables. Se incluyen todos los adjuntos de todas las secciones (incluidos urbanismo y censo), sin filtro por tema.
- [Empleo Público del Ayuntamiento](https://www.guadamur.es/empleo-publico-2/): listado municipal de convocatorias y documentos asociados. Se incluyen todos los adjuntos expuestos.

El adaptador combina las tres fuentes, elimina duplicados por ID derivado de la identidad documental y marca el resultado parcial si falla alguna página, aparece un bucle o se alcanza el tope de páginas. En cada archivo web conserva el nombre publicado y la URL del adjunto y de la página de listado. No deduce fecha de publicación a partir del directorio de subida de WordPress.

## Captura de verificación

Captura local realizada el **2026-12-06** mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` dirigido a `evidence/`.

- Páginas consultadas: 3 (1 del tablón Gestiona, 1 del archivo Bandos/Anuncios y 1 de Empleo Público). Ninguna fuente mostró paginación adicional en esta lectura; el tablón compartido tampoco requirió clics de «Más publicaciones».
- Resultado: **11 avisos**, `complete: true`, sin páginas fallidas ni límite alcanzado. El JSONL y el estado de la captura están en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- Gestiona: 4 avisos. Tres de categoría original `Bandos`, procedimiento `Padrón Fiscal`, expedientes `338/2026`, `307/2026` y `283/2026`, publicados respectivamente el **2026-11-06**, **2026-10-13** y **2026-09-18**. El cuarto es `LISTA DEFINITIVA ADMITIDOS 2026-2027`, categoría `Anuncios`, procedimiento `Servicios Públicos`, expediente `105/2026`, publicado el **2026-06-16**. Los títulos, descripciones y enlaces de vista previa se preservan en el JSONL.
- Archivo Bandos/Anuncios: 3 adjuntos, dos en `URBANISMO` (ANUNCIO y PROYECTO REPARCELACION UA 09) y uno en `EXPOSICIÓN PÚBLICA DEL CENSO ELECTORAL`. La página no documenta fecha de publicación para estos elementos.
- Empleo Público: 4 adjuntos (ANUNCIO, BASES, LISTA ADMITIDOS Y EXCLUIDOS y ACTA DE SELECCIÓN), conservados bajo el título de la página. No se asignó fecha porque la página no publica fechas junto a esos enlaces.

Los documentos de la web municipal son complementarios al tablón; no se retiraron por no aparecer en la sede. Las clases de los 11 registros quedan `pendiente` para clasificación posterior.

## Límites y enlaces relacionados

- El Ayuntamiento publica un [Perfil del Contratante](https://www.guadamur.es/perfil-del-contratante/) y enlaza allí documentación de contratación. Se registra como enlace útil, pero no se trata como tablón/archivo de anuncios: los servicios de contratación y el BOP provincial general quedan fuera del alcance municipal definido. No se consultó ni incorporó el BOP general de Toledo.
- Las páginas de [Urbanismo](https://www.guadamur.es/urbanismo/) y del [Plan de Ordenación Municipal](https://www.guadamur.es/planos-informacion-2/) exponen documentación de planeamiento, pero no un inventario o feed fiable y exhaustivo de nuevos proyectos. Por ello `proyectos.enabled: false`; la captura de anuncios sí conserva los avisos urbanísticos publicados en las fuentes anteriores.
- No se verificó un registro público de licencias concedidas: `licencias.enabled: false`. `schedule.enabled: false` y `geocode.jitter_missing: false`.
