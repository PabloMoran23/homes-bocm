# Valdeganga: fuentes municipales

## Tablón oficial y cobertura

El Ayuntamiento enlaza su **Tablón de Anuncios** a la sede electrónica de SediPualba. La captura usa el tablón público municipal y recorre tanto los anuncios publicados como el archivo de publicaciones anteriores:

- [Tablón municipal: anuncios publicados](https://valdeganga.sedipualba.es/tablondeanuncios/default.aspx)
- [Archivo del tablón (`pub=false`)](https://valdeganga.sedipualba.es/tablondeanuncios/default.aspx?pub=false)
- [RSS oficial del tablón](https://valdeganga.sedipualba.es/tablondeanuncios/tablon_rss.aspx)
- [Ejemplo de ficha pública y enlaces a documentos](https://valdeganga.sedipualba.es/tablondeanuncios/anuncio.aspx?id=74342)
- [Web oficial del Ayuntamiento](https://valdeganga.es/), cuyo enlace «Tablón de Anuncios» remite a la sede anterior.

La sede responde sin autenticación. La lista vigente contiene 18 anuncios. El archivo anuncia 13 páginas: se visitaron las páginas 1–13 (30 registros en cada una de las páginas 1–12 y 14 en la página 13), para 374 registros históricos. El RSS repite publicaciones recientes y se une por el ID oficial del anuncio. Se consultó la ficha pública de cada ID único. La unión de las listas actual y de archivo dio **392 anuncios únicos**; se conservaron los 392 en `evidence/anuncios.jsonl`. El estado local de la captura (`evidence/anuncios_state.json`) indica `complete: true`, 12 cambios de página y 392 registros.

Las fechas de publicación explícitas van de **2014-04-14** a **2026-12-03**. 389 fichas/listados exponen además fecha fin. 387 anuncios enlazan documentos adjuntos; la ficha presenta enlaces oficiales de apertura y descarga. La lista no publica descripción, expediente, categoría ni procedimiento; no se rellenaron esos campos. Los avisos sin adjuntos se conservaron igualmente. Entre los contenidos capturados hay asuntos ajenos al urbanismo, por ejemplo [CONVOCATORIA PLENO ORDINARIO 04/11/2026](https://valdeganga.sedipualba.es/tablondeanuncios/anuncio.aspx?id=73662), publicaciones del censo electoral y avisos fiscales. No se aplican filtros temáticos.

La página municipal [Anuncios](https://valdeganga.es/anuncios/) es una página informativa con entradas antiguas y no ofrece otro inventario oficial de edictos; el enlace municipal específico del tablón apunta a SediPualba. La sede también enlaza el [Perfil del Contratante](https://contrataciondelestado.es/wps/portal/!ut/p/b0/04_Sj9CPykssy0xPLMnMz0vMAfIjU1JTC3Iy87KtClKL0jJznPPzSooSSxLzSlL1w_Wj9KMyU5wK9CPTqsK9szIiQspCLUrTTBKd_LXLAnMCbW31C3JzHQGfgZMd/), que se deja como referencia: es un servicio de contratación separado. No se ha añadido el BOP provincial general, que no es el tablón municipal ni un archivo dedicado a este Ayuntamiento.

## Planeamiento y otros componentes

No se verificó un feed municipal fiable de expedientes de planeamiento que permita una captura normal de proyectos; `proyectos.enabled` queda en `false`. Las publicaciones municipales relativas a planeamiento que aparezcan en el tablón sí quedan incluidas como anuncios. `licencias.enabled` y `schedule.enabled` están desactivados, y `geocode.jitter_missing` permanece en `false`.

## Implementación y validación

`municipio/adapters/valdeganga.py` implementa el contrato `BoardResult`, conserva IDs estables basados en el identificador de anuncio SediPualba y declara truncamiento ante fallos de páginas o fichas. La paginación del archivo usa el selector WebForms del propio sitio. No se observaron páginas fallidas ni límites durante esta lectura en vivo.

Prueba determinista ejecutada con el intérprete municipal solicitado:

```text
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_valdeganga
Ran 3 tests ... OK
```
