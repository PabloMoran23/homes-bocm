# El Castillo de las Guardas (41031)

## Fuentes de anuncios

- Tablón oficial de la Sede Electrónica (Gestiona): https://elcastillodelasguardas.sedelectronica.es/board/
- Inicio oficial, que enlaza el tablón y muestra una selección reciente: https://elcastillodelasguardas.sedelectronica.es/
- Portal municipal, sección Bandos (archivo de contenidos municipales): https://elcastillodelasguardas.es/es/ayuntamiento/bandos-00001/
- Archivo municipal de noticias: https://elcastillodelasguardas.es/es/actualidad/noticias/

El origen de captura es el tablón de la sede, un tablero Gestiona. Se emplea el
lector compartido `municipio.gestiona_board`; no se aplican filtros de materia,
categoría o fecha. La sede mostró la acción «Más publicaciones», que el lector
recorrió en dos llamadas AJAX, conservando la cookie de sesión. El resultado
live del 2026-12-06 recorrió la página inicial y las dos páginas sucesivas: 28
avisos, `clicks=2`, `truncated=false` y `complete=true`. Los 28 tenían enlace
de documento, expediente, descripción y fecha de publicación documentados; no
se publicó fecha de fin en ninguno. Las fechas explícitas abarcan 2015-09-16 a
2026-12-04. Categorías originales: Anuncios (23) y Presupuesto (5). Los
procedimientos disponibles fueron Selecciones de Personal y Provisiones de
Puestos (13), Modificaciones Presupuestarias (5), Subvenciones Solicitadas a
Otra Administración (4), Otros (4), Procedimiento Genérico (1) y Declaración
de un Bien Patrimonial en relación a la Finca sita en Pza. el Regajo, 14 (L
Alcornocosa) (1). Todos quedan como `pendiente` para clasificación posterior.

La sede no expuso un enlace de archivo histórico separado en su navegación ni
en el tablón consultado; la lectura abarca todos los resultados que la propia
lista hizo accesibles en esta sesión. El portal municipal enlaza además una
sección «Bandos» con entradas históricas y un archivo general de noticias. Son
contenidos CMS independientes, no una réplica identificada del tablón de
edictos; se registran como enlaces útiles, pero no se mezclan noticias y
eventos generales con el tablero oficial. El BOP general de Sevilla se excluye
por ser un boletín provincial general, sin archivo dedicado exclusivamente al
municipio. El perfil de contratante también es un servicio distinto y no forma
parte de esta captura.

## Planeamiento y otros feeds

Se revisó la sección municipal Infraestructura y Urbanismo:
https://elcastillodelasguardas.es/es/infraestructura-urbanismo/
Publica noticias y referencias puntuales (incluidas licitaciones y obras), pero
no presenta un inventario estable verificable de instrumentos de planeamiento
o expedientes urbanísticos. Por ello `proyectos.enabled=false`; no se inventan
proyectos ni coordenadas. Licencias y agenda quedan desactivadas. El portal
municipal general y las noticias son enlaces informativos, no feeds de datos de
planeamiento.

## Evidencia local y pruebas

La captura de `municipio.anuncios_runner.update` se guardó en `evidence/`:
`anuncios.jsonl` (28 registros) y `anuncios_state.json` (`complete=true`). La
prueba automatizada fija metadatos de un aviso de empleo (no urbanismo) y
verifica una lectura Gestiona de más de una página, incluyendo deduplicación y
fin normal del paginador.
