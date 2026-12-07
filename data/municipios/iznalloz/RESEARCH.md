# Iznalloz — INE 18105

Investigación y captura pública: 7 de diciembre de 2026.

## Tablón municipal

Fuente oficial principal: https://iznalloz.sedelectronica.es/board/

La sede electrónica oficial usa Gestiona. Su mapa público del sitio,
https://iznalloz.sedelectronica.es/sitemap.0, expone el tablón general y siete
listas por área. El adaptador consulta el sitemap y usa el lector compartido
`municipio.gestiona_board.read_board` en cada lista:

- https://iznalloz.sedelectronica.es/board/ — listado general
- https://iznalloz.sedelectronica.es/board/975040b6-f59b-11de-b600-00237da12c6a — Anuncios
- https://iznalloz.sedelectronica.es/board/975b37c8-f59b-11de-b600-00237da12c6a — Ayudas y Subvenciones
- https://iznalloz.sedelectronica.es/board/974e6d5e-f59b-11de-b600-00237da12c6a — Bandos
- https://iznalloz.sedelectronica.es/board/9753e838-f59b-11de-b600-00237da12c6a — Empleo Público
- https://iznalloz.sedelectronica.es/board/97521486-f59b-11de-b600-00237da12c6a — Ordenanzas y reglamentos
- https://iznalloz.sedelectronica.es/board/9755bc62-f59b-11de-b600-00237da12c6a — Órganos de gobierno
- https://iznalloz.sedelectronica.es/board/97579028-f59b-11de-b600-00237da12c6a — Presupuesto
- https://iznalloz.sedelectronica.es/board/975963e4-f59b-11de-b600-00237da12c6a — Urbanismo

Captura real mediante `municipio.anuncios_runner.update` con el directorio de
salida fijado a `evidence/`: 8 anuncios únicos en 9 páginas de tablón; 0 clics
de paginación; `truncated: false`, `complete: true`. La consulta del sitemap
descubrió esas mismas nueve páginas. Los listados por área devolvieron,
respectivamente, 7, 0, 0, 0, 0, 0, 1 y 0 filas; las filas del tablón general se
solapan con las listas de área y se deduplican por ID de documento Gestiona.
No se detectó control «Mostrar más» en ninguna lista.

La evidencia local está en `evidence/anuncios.jsonl` y
`evidence/anuncios_state.json`. Cada fila conserva URL oficial del documento,
título, fecha de publicación documentada, expediente, descripción, categoría y
procedimiento originales. No se halló fecha de fin. Las fechas presentes son
2026-12-01; 2026-11-25 (2 avisos); 2026-11-17 (2); 2026-11-12;
2025-04-08; y 2025-01-20. Se capturaron registros de órganos de gobierno,
modificaciones presupuestarias, subvenciones/solicitudes y administración
electrónica; no se filtró ninguna categoría. La clasificación nueva queda
`pendiente` para el pipeline compartido.

El mapa del sitio y la página del tablón no ofrecen un archivo público ni una
lista de anuncios retirados; el tablón observado corresponde a anuncios
expuestos actualmente. No se encontró una fuente municipal alternativa de
archivo. La sede enlaza el Perfil de contratante a
https://contrataciondelestado.es/, que es un servicio separado de contratación,
y el BOP de Granada
https://bop.dipgra.es/publica/buscador-anuncios/resultados-anuncios/index.html
es un boletín provincial general; ambos quedan fuera del tablón municipal
capturado. El BOP es útil como fuente oficial de publicaciones provinciales,
pero no se usa como sustituto del tablón.

## Planeamiento y proyectos

No se identificó un feed vivo municipal de expedientes de planeamiento ni una
lista oficial de propuestas en curso en la sede revisada. El instrumento
histórico verificable es el PGOU de Iznalloz, publicado oficialmente por BOJA:
https://www.juntadeandalucia.es/boja/2013/37/46. El encabezado del anuncio está
fechado 2013-02-15 y refiere acuerdos de aprobación de 2006-05-24 y 2011-06-08.
Es una publicación estática del instrumento, no un feed municipal de proyectos
en curso; por ello `proyectos.enabled: false`. No se generan expedientes o
geometrías inferidos de ese documento. `licencias.enabled: false` porque no se
verificó registro público de licencias concedidas.

## Pruebas y estado

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
-m unittest municipio.test_iznalloz -v`: 3 pruebas correctas. Cubren la
preservación de un aviso no urbanístico, la lectura de una página adicional y
la detección de listas de categorías expuestas en sitemap.
