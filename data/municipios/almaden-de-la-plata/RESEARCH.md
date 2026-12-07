# Almadén de la Plata: fuentes municipales

## Tablones capturados

La captura del 6 de diciembre de 2026 consultó ambos tablones oficiales que
pude verificar:

1. [Tablón de Anuncios del Ayuntamiento](https://almadendelaplata.es/es/ayuntamiento/tablon-de-anuncios/).
   El archivo público expone ocho páginas, desde la portada hasta
   [la página 8](https://almadendelaplata.es/es/ayuntamiento/tablon-de-anuncios/index.html?page=8).
   Se visitaron la portada y las páginas [2](https://almadendelaplata.es/es/ayuntamiento/tablon-de-anuncios/index.html?page=2),
   [3](https://almadendelaplata.es/es/ayuntamiento/tablon-de-anuncios/index.html?page=3),
   [4](https://almadendelaplata.es/es/ayuntamiento/tablon-de-anuncios/index.html?page=4),
   [5](https://almadendelaplata.es/es/ayuntamiento/tablon-de-anuncios/index.html?page=5),
   [6](https://almadendelaplata.es/es/ayuntamiento/tablon-de-anuncios/index.html?page=6),
   [7](https://almadendelaplata.es/es/ayuntamiento/tablon-de-anuncios/index.html?page=7)
   y la página 8.
   Se recorrieron las ocho páginas sin filtros y se abrieron los 72 detalles
   publicados desde ellas para conservar sus descripciones, expedientes y
   adjuntos enlazados. Las entradas repetidas entre páginas se deduplicaron.
2. [eTablón electrónico de edictos de Almadén de la Plata](https://sede.almadendelaplata.es/tablon-1.0/do/entradaPublica?ine=41009),
   alojado por INPRO, de la Diputación de Sevilla. Se leyó la lista municipal
   sin seleccionar categorías ni fechas. El servicio mostró cinco registros y
   «mostrando todos». Su búsqueda pública por rango amplio (01/01/2000 a
   06/12/2026) devolvió los mismos cinco registros; no expuso una lista
   histórica adicional ni páginas siguientes.

La unión deduplicada produjo 73 avisos: 68 registros del tablón web y cinco
del eTablón. No fallaron páginas ni detalles. `BoardResult.truncated` fue
`false`; el estado local marca `complete: true`. Los archivos HTML originales
de las ocho páginas de archivo, el eTablón y los 72 detalles están en
[`evidence/source_pages/`](../../../evidence/source_pages/), con el índice
de URLs en [`index.json`](../../../evidence/source_pages/index.json). La
captura JSONL y su estado quedaron en ese mismo directorio de evidencia.

## Metadatos de la captura

- 72 avisos tenían fecha de publicación y fecha de fin documentadas. El rango
  de fechas de publicación fue 2024-06-17 a 2026-12-04. Un aviso no mostraba
  fecha en la fuente.
- Se conservaron las cinco categorías originales y los cinco valores de
  «Origen» del eTablón. «Origen» identifica el departamento de procedencia, no
  un procedimiento, por eso se mantiene como `origen`. No se publicó un campo
  separado de procedimiento.
- 68 avisos tienen descripción disponible; uno identifica expediente.
- 63 avisos tienen enlaces a adjuntos; se conservaron 87 URLs absolutas de
  documentos e imágenes.
- Los 73 registros se crean con `clase: pendiente` para clasificación
  posterior.

Los avisos de la categoría municipal «ANUNCIOS B.O.P.» sí están incluidos
cuando aparecen en el eTablón. No se añadió el BOP general de Sevilla ni el
perfil de contratación independiente: ninguno es un tablón municipal dedicado.

## Planeamiento y cobertura restante

El [portal municipal de transparencia publica las Normas Subsidiarias y la
adaptación del PGOU](https://transparencia.almadendelaplata.es/es/transparencia/indicadores-de-transparencia/indicador/Normas-Subsidiarias-Municipales-y-PGOU-Adaptacion-Parcial-de-las-N.S.M./),
además de documentos urbanísticos históricos. No encontré un listado fiable y
actualizable de expedientes de planeamiento en curso que pueda alimentar el
inventario normal de proyectos. Por ello `proyectos.enabled` permanece en
`false`; los documentos de planeamiento sirven como referencia municipal, no
como feed de actuaciones vigentes. Licencias y calendario también quedan
desactivados; las coordenadas ausentes no reciben jitter.
