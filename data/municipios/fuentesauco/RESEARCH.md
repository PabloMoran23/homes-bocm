# Fuentesaúco — fuentes y cobertura

## Tablón de anuncios

- Tablón oficial de la sede electrónica (Gestiona): <https://fuentesauco.sedelectronica.es/board/>. Consultado el 2026-12-06 mediante `municipio.anuncios_runner.update`; el adaptador invoca el lector común `municipio.gestiona_board.read_board` y une los archivos oficiales municipales detallados abajo.
- Acceso de referencia de la sede: <https://fuentesauco.sedelectronica.es/info.0>.
- El tablón Gestiona devolvió 4 avisos en 1 página, 0 clics de «Mostrar más». Las dos listas oficiales del archivo web añadieron 7 documentos (2 convocatorias y 5 ordenanzas/reglamentos), para una unión deduplicada de 11 registros. La lectura terminó sin errores (`truncated=false`, `complete=true`). Los 4 registros Gestiona traen título, expediente, procedimiento, categoría, descripción, URL de documento y fecha de publicación; ninguno muestra fecha de fin. Los 7 registros del archivo municipal traen título, categoría, URL de detalle y fecha publicada.

| Fecha publicada | Categoría | Título | Expediente | Procedimiento |
|---|---|---|---|---|
| 2026-12-01 | Urbanismo | InforPublicaOficioAyto. Fuentesaúco | 724/2026 | Procedimiento Genérico |
| 2026-06-11 | Bandos | BANDO USO DE CONTENEDORES | 59/2026 | Procedimiento Genérico |
| 2026-05-07 | Empleo Público | RESOLUCIÓN DE ALCALDÍA LISTA DEFINITIVA DE PUNTUACIONES | 732/2025 | Selecciones de Personal y Provisiones de Puestos |
| 2025-10-29 | Empleo Público | PUBLICACION BOP OFERTA DE EMPLEO PUBLICO | 541/2025 | Selecciones de Personal y Provisiones de Puestos |

Los registros se guardaron como `pendiente` para clasificación posterior. El tablón actual no ofrece paginación en esta lectura. La prueba unitaria simula la secuencia Ajax de una segunda página del lector compartido.

La web municipal mantiene además estas páginas tituladas “Tablón de Anuncios”: [Convocatorias](https://www.fuentesauco.es/web/p_43_contenedor2486b.html?seccion=s_ldoc_d11_v1.jsp&codbusqueda=1617&language=es&codResi=4&codMenuPN=95&codMenu=1097&layout=p_20_contenedor1.jsp&level=1) (2 documentos, publicados 2017-10-20 y 2016-08-31) y [Ordenanzas y Reglamentos](https://www.fuentesauco.es/web/p_43_contenedor29d3c.html?seccion=s_ldoc_d11_v1.jsp&codbusqueda=111&language=es&codResi=4&codMenuPN=95&codMenu=115&layout=p_20_contenedor1.jsp&level=1) (5 documentos, publicados 2016-08-30 y 2011-05-09). El adaptador consulta ambas en cada lectura y las une con el tablón Gestiona mediante IDs estables basados en el identificador de contenido municipal. No presentan paginación. Se preservan las páginas consultadas en `evidence/archive-convocatorias.html` y `evidence/archive-ordenanzas.html`.

No se encontró un espejo dedicado municipal alojado por la Diputación. El [BOP general de Zamora](https://www.diputaciondezamora.es/servicios/bop/) publica disposiciones provinciales y edictos municipales; no es un archivo dedicado al tablón municipal y queda fuera de esta captura. La plataforma independiente de contratación también queda fuera del alcance.

## Planeamiento / salida normal

Feed municipal verificado: [Planeamiento Urbanístico](https://www.fuentesauco.es/web/p_20_contenedor1a7d6.html?codMenu=134&codMenuPN=95&codResi=4&codbusqueda=139&language=es&layout=p_20_contenedor1.jsp&level=1&seccion=s_ldoc_d11_v1.jsp). La página oficial tiene dos páginas numeradas, seguidas por el adaptador; la lectura produjo 17 documentos/listados únicos. Se conservan las fechas solo cuando la lista las publica; el inventario no aporta fechas parseables en sus enlaces, así que `fecha` y `fecha_publicacion` quedan vacías. No se asigna geometría ni se afirma preparación para publicación. Las dos páginas se conservaron en `evidence/planeamiento-page-1.html` y `evidence/planeamiento-page-2.html`; salida de muestra en `evidence/proyectos.jsonl`.

Las normas subsidiarias y modificaciones también aparecen en publicaciones del BOCyL/BOP; esos boletines generales no sustituyen el inventario municipal. No se verificó un registro público completo de licencias concedidas. Licencias y calendario quedan desactivados; jitter de geocodificación faltante queda desactivado.

## Validación y archivos de evidencia

- `python -m unittest municipio.test_fuentesauco`: 4 pruebas correctas (anuncio no urbanístico, segunda página simulada, archivo municipal con fecha e inventario urbanístico).
- Captura en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; estado completo, 11 filas deduplicadas.
- HTML de la primera página del tablón, página de inicio municipal y listas auxiliares preservados bajo `evidence/`.
