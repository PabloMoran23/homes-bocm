# Santa Olalla (Toledo): fuentes y cobertura

## Anuncios

Captura comprobada el 5 de diciembre de 2026 con acceso público de solo lectura.
El manifest dirige `anuncios_update` al lector municipal, que usa el lector
compartido de Gestiona para el tablón y añade las páginas oficiales que mantienen
archivos municipales de publicaciones:

| Feed | URL | Páginas recorridas | Registros |
| --- | --- | ---: | ---: |
| Tablón activo de la sede Gestiona | <https://santaolalla.sedelectronica.es/board/> | 1 | 2 |
| Archivo municipal «Bandos Municipales» | <https://www.santaolalla.es/index.php/tu-ayuntamiento/bandos-municipales> | 2 | 25 |
| Publicaciones de la Oficina Municipal de Ayuda al Desempleado | <https://www.santaolalla.es/index.php/areas-municipales/educacion-y-empleo/oficina-municipal-de-ayuda-al-desempleado> | 1 | 13 |

Resultado: **40 anuncios sin duplicados**, `truncated=false`. El tablón Gestiona
no mostró control «Mostrar más» en esta lectura (0 llamadas AJAX). El archivo de
Bandos expuso una segunda página mediante «Siguiente» y se recorrieron ambas; la
página de empleo no mostró paginación. No apareció un enlace público a un archivo
histórico en la sede Gestiona. Se preservaron las páginas fuente en `evidence/`.

Las fechas de publicación explícitas están disponibles para 13 de los 40
registros: los dos anuncios Gestiona, cinco títulos del archivo de Bandos y seis
procesos del área de empleo que incluyen una fecha completa en el título de su
documento de publicación. No se asignaron fechas a títulos que solo contienen un
año ni fechas de fin que la fuente no muestra. El tablón Gestiona ofrece
expediente, procedimiento, categoría y descripción en los dos registros. Los
archivos web ofrecen categoría y título/descripción para todos sus registros, y
enlaces a documentos adjuntos (25 bandos y 35 documentos agrupados en 13 procesos
de empleo). No hay coordenadas.

No se detectó una página inaccesible ni un fallo de paginación durante la captura.
Los archivos web son los históricos que el propio Ayuntamiento publica en esas
listas; no se presume que contengan anuncios retirados o documentos que ya no
figuren en ellas.

Fuentes oficiales adicionales revisadas y límites de alcance:

- <https://www.santaolalla.es/index.php/portal-transparencia/perfil-del-contratante>:
  perfil de contratación municipal separado, fuera del tablón/archivo de avisos;
  se conserva como enlace útil, pero no se mezcla con la captura del tablón.
- <https://bop.diputoledo.es/>: BOP provincial general. No es un boletín municipal
  dedicado y no forma parte de este feed.
- La web municipal enlaza además con el DOCM para convocatorias que también se
  publican allí. No se captura el diario autonómico general.

## Proyectos y planeamiento

El área municipal de Urbanismo enlaza cuatro páginas oficiales con documentos
identificables: [Normas Subsidiarias](https://www.santaolalla.es/index.php/areas-municipales/obras-publicas-y-urbanismo/normas-subsidiarias), [Modificación puntual n.º 6](https://www.santaolalla.es/index.php/areas-municipales/obras-publicas-y-urbanismo/urbanismo/modificacion-puntual-n-6-nnss), [PAU sector 3](https://www.santaolalla.es/index.php/areas-municipales/obras-publicas-y-urbanismo/urbanismo/bases-pau-sector-3-nn-ss-santa-olalla) y [PAU sector 12B](https://www.santaolalla.es/index.php/areas-municipales/obras-publicas-y-urbanismo/urbanismo/bases-pau-sector-12b). El índice está en <https://www.santaolalla.es/index.php/areas-municipales/obras-publicas-y-urbanismo>.
Se mantiene `proyectos.enabled=true`; el adaptador genera cuatro registros con
sus ocho documentos enlazados. Las páginas no proporcionan fechas normalizadas,
fases actuales ni geometrías verificables, por lo que estos campos quedan vacíos
y `publication_ready=false`. El inventario es de planeamiento municipal, no un
feed de licencias. `licencias.enabled=false`, `schedule.enabled=false` y
`geocode.jitter_missing=false`.
