# Mazcuerras: fuentes públicas

Revisión y captura: 2026-12-06. INE 39041, Cantabria, Cantabria.

## Anuncios

Fuentes municipales consultadas sin filtrar por asunto:

- [Tablón de edictos electrónico](https://sedemazcuerras.simplificacloud.com/). La sede enlaza desde su portada al [servicio público del tablón](https://sedemazcuerras.simplificacloud.com/ABSIS/EAD/WebsPublicacion/eMiservicio/castellano/Externos/ASP/enlacesPortada/EnlacesPortadaSede.asp?enlacePortada=tablon). El portal usa una redirección HTML para inicializar una sesión pública; el adaptador sigue ese enlace y consulta los detalles y documentos asociados.
- [Archivo municipal “Bandos y edictos”](https://www.aytomazcuerras.es/bandos-edictos/), paginado con `?pagina=N` y con facetas anuales de 2015 a 2026.
- [Archivo municipal “Edictos”](https://www.aytomazcuerras.es/edictos/), paginado con `?pagina=N` y con facetas anuales de 2015 a 2023.
- [Archivo municipal “Ordenanzas municipales”](https://www.aytomazcuerras.es/ordenanzas-municipales/), paginado con `?pagina=N`; se incluye como archivo oficial de normas.
- [Normas subsidiarias](https://www.aytomazcuerras.es/normas-subsidiarias/), archivo de publicaciones de planeamiento.

La portada municipal identifica la sede electrónica y estos archivos están enlazados desde la navegación oficial. La sede mostró cuatro avisos vigentes, sin paginador ni archivo histórico navegable en el listado consultado; también muestra una opción “Búsqueda avanzada”, que no expuso una lista histórica adicional en la consulta pública. Los archivos municipales se recorrieron hasta alcanzar los totales que publican sus facetas anuales. La página municipal de [Presupuestos](https://www.aytomazcuerras.es/presupuestos/) devolvió cero publicaciones en esta lectura. El BOC general y el perfil/plataforma de contratación son fuentes provinciales o de contratación separadas, no tablones municipales dedicados, y quedan fuera de esta captura.

## Captura de anuncios

La lectura en vivo con `municipio.anuncios_runner.update` escribió `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: 166 avisos deduplicados, todos `clase: pendiente`. El estado indica `complete: false` porque dos páginas de detalle enlazadas desde los archivos municipales responden HTTP 404; se conservó el resumen y los metadatos de sus páginas de listado:

- [Bando: salubridad en vías públicas](https://www.aytomazcuerras.es/bandos-edictos/bando-salubridad-vias-publicas), listado en dos entradas duplicadas.
- [Edicto de 23 de marzo de 2017](https://www.aytomazcuerras.es/edictos/edicto-23-de-marzo-de-2017), listado en dos entradas duplicadas.

Se probaron las variantes con y sin barra final y el dominio municipal con y sin `www`; las cuatro variantes de detalle también dieron 404. Las entradas siguieron incluidas desde los listados. Los recuentos de origen fueron:

| Fuente | Listados recorridos | Entradas únicas en la captura | Fechas de publicación documentadas | Metadatos de origen |
| --- | ---: | ---: | --- | --- |
| Tablón electrónico | 1 listado + 4 detalles | 4 | 2026-11-09 a 2026-11-24 | Procedencia, tipo de documento, fecha de fin y enlaces PDF/XML |
| Bandos y edictos | 17 páginas + 79 detalles (1 detalle 404) | 79 | 2015-09-11 a 2026-05-04 | Categoría original `Bandos`, descripción y enlace de publicación |
| Edictos | 10 páginas + 49 detalles (1 detalle 404) | 49 | 2015-10-20 a 2023-09-25 | Categoría original `General`, descripción y enlace de publicación |
| Normas subsidiarias | 1 página + 5 detalles | 5 | 2020-03-23 a 2026-05-26 | Categoría original `General`, descripción y enlace de publicación |
| Ordenanzas municipales | 6 páginas + 29 detalles | 29 | 2019-08-01 a 2024-04-03 | Categoría original `Ordenanzas`, descripción y enlace de publicación |

El tablón conserva cuatro fechas de fin, del 2026-12-07 al 2026-12-29, y ocho enlaces de archivo en total (PDF y XML para cada aviso). Las facetas de los archivos indican 81 entradas de Bandos, 50 de Edictos, 5 de Normas subsidiarias y 29 de Ordenanzas; la captura deduplicó dos URLs repetidas en Bandos y una en Edictos. La respuesta del runner registró `clicks: 199`, 166 filas y captura parcial por los dos detalles que no están disponibles.

## Planeamiento y otras coberturas

El [archivo oficial de Normas subsidiarias](https://www.aytomazcuerras.es/normas-subsidiarias/) ofrece cinco publicaciones identificadas por título (facetas: 2026 y 2020); es un feed municipal verificable y separado de los anuncios, por lo que `proyectos.enabled` queda activado. Fechas de publicación documentadas: 2020-03-23, 2020-03-24, 2020-03-25, 2020-03-26 y 2026-05-26. No se encontró geometría asociada verificable.

`licencias.enabled` y `schedule.enabled` quedan desactivados: no se verificó un registro público fiable de licencias concedidas ni un calendario oficial de ejecución de proyectos. Las coordenadas faltantes no se generan (`geocode.jitter_missing: false`).

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_mazcuerras` ejecuta tres pruebas deterministas: aviso no urbanístico, recorrido de páginas de archivo y parseo del tablón electrónico.
