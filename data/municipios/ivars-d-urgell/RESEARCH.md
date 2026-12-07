# Ivars d'Urgell — research

## Anuncios

Fuentes oficiales capturadas por el adaptador:

- [Tauler d'anuncis de la Seu Electrònica](https://ivarsdurgell.eadministracio.cat/board), servicio municipal AOC. El listado incluye documentos en exposición y secciones temáticas, además de la sección «Arxiu». La captura lee la página pública del tablero y preserva los documentos expuestos.
- [Tauler electrònic municipal](https://ivarsurgell.ddl.net/tramits/tauler-electronic) y [Altres publicacions: edictes, projectes](https://ivarsurgell.ddl.net/tramits/altres-publicacions), alojados por la Diputació de Lleida. Se recorren sus enlaces públicos y páginas de detalle; las filas repetidas se deduplican por URL/documento.

Captura en vivo con `anuncios_runner.update` el 2026-12-06, con `manifest._output_dir=evidence/`: `status=ok`, 95 registros únicos, 9 páginas adicionales visitadas, `truncated=true` / `complete=false`. La prueba del lector encontró la entrada del tablero, sus vistas públicas `?x=` (incluido «Arxiu»), `/tramits/tauler-electronic`, `/tramits/altres-publicacions` y las páginas enlazadas `/tramits/altres-publicacions/edictes`, `/tramits/altres-publicacions/edictes/anunci-daprovacio-inicial-de-la-modificacio-puntual-del-poum-num-5`, `/tramits/altres-publicacions/proces-de-seleccio-estabilitzacio-ocupacio-temporal-personal-llar-infants`, `/tramits/altres-publicacions/proces-de-seleccio-estabilitzacio-ocupacio-temporal-personal-aula-musica`, `/tramits/altres-publicacions/modificat-del-projecte-dampliacio-de-les-piscines-municipals-a-vallverd` y el enlace público al anexo DOCM de secretaría. La lectura queda parcial porque al menos una petición de página enlazada falló; el runner conserva `complete=false` para evitar retirar anuncios por error. La página fuente no ofrece metadatos para completar ese vacío.

De los 95 registros, 8 proceden del tablero electrónico y 87 de las publicaciones municipales alojadas por la Diputació (incluidos documentos enlazados). Diez registros traen fecha explícita: 2026-12-02, 2026-11-26, dos del 2026-11-24, 2026-11-19, 2026-10-27, 2026-09-21, 2026-01-16 y dos del 2023-01-26. Las filas del tablero muestran categoría/título combinados; el adaptador no inventa la categoría ni fechas si no están inequívocamente publicadas. No se incluyen el BOP de Lleida general ni el perfil independiente de contratación; son feeds provinciales/contractuales fuera del tablero municipal.

## Planeamiento y proyectos

El portal municipal ofrece [Informació Urbanística](https://ivarsurgell.ddl.net/ajuntament/informacio-urbanistica) y una colección documental de [otros edictos y proyectos](https://ivarsurgell.ddl.net/tramits/altres-publicacions). Esto acredita documentos de proyectos/planeamiento municipal, pero no un registro estructurado, continuo y fiable de expedientes de planeamiento; la cobertura de proyectos es documental y no se infieren fechas ni geometrías. Licencias y calendario quedan desactivados.
