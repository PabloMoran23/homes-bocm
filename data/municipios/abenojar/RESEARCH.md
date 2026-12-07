# Abenójar — INE 13001

Verificación en vivo: 2026-12-06. Adaptador de anuncios implementado con
lectura pública y de solo lectura. El capture local terminó con 32 registros,
`complete: true` y `truncated: false`; los registros quedan pendientes de la
clasificación compartida.

## Fuentes oficiales capturadas

- [eTablón municipal de la Diputación de Ciudad Real](https://etablon.dipucr.es:4443/eTablon/tablon.jsf?entidad=104), enlazado desde la
  [sede de Abenójar](https://sedescr.dipucr.es/abenojar/). Se visitó «Últimas
  publicaciones» y se pulsó «Ver Histórico» en la sesión pública. Ambas listas
  devolvieron cero filas; el formulario de histórico cambió a «Volver al
  tablón», confirmando que se consultó la lista archivada. El calendario de la
  sede informa que no hubo publicaciones recientes en los veinte días previos.
  No se inventan registros para el tablón vacío.
- [Ofertas de empleo del Ayuntamiento](https://www.abenojar.es/ofertas-empleo).
  Una página, dos avisos: «PROGRAMA APOYO ACTIVO AL EMPLEO. Orden 46/2026, de 7
  de abril…» y «PROCESO SELECTIVO EDUCADOR/A SOCIAL». El primero conserva la
  fecha documental explícita `2026-04-07`; el segundo no tiene fecha de
  publicación indicada y enlaza diez documentos de su proceso selectivo.
- [Tablón de anuncios municipal](https://www.abenojar.es/tablon-anuncios-ayto)
  y su página enlazada de [medidas COVID-19](https://www.abenojar.es/covid).
  Una entrada, «Medidas especiales Salud Pública COVID-19», con un PDF adjunto.
  No se asignó fecha: la página no documenta una fecha de publicación de ese
  aviso.
- [Archivo municipal de ordenanzas](https://www.abenojar.es/ordenanzas). Una
  página con 22 ordenanzas fiscales y 7 no fiscales; cada registro conserva el
  título de la tarjeta y el enlace oficial al PDF. La página no ofrece fechas
  de publicación y no se añadieron fechas.

Son seis páginas HTML capturadas: tablón actual, histórico, empleo, tablón
municipal, detalle COVID y ordenanzas. Las dos listas del eTablón estaban en una
página cada una y vacías; las páginas del Ayuntamiento no tienen paginación.
Las pruebas usan una fuente sintética paginada y confirman que el lector recorre
la página 2, además de comprobar un aviso no urbanístico de empleo.

## Alcance y límites

El inicio municipal enlaza el tablón de la Diputación. Su página
`/tablon-anuncios-ayto` y la lista de empleo son publicaciones municipales
separadas, por eso se combinan con el eTablón. La página municipal
[/tablon-anuncios](https://www.abenojar.es/tablon-anuncios) se identifica como
«TABLÓN DE ANUNCIOS EXTERNOS» y contiene información general sobre bonos
sociales, no avisos municipales; no se mezcla con la captura. El sitio también
enlaza un archivo de plenos de 2012–2021, que contiene actas, no un tablón o
archivo de anuncios. Las convocatorias de sesiones se cubren en el eTablón.

El [BOP general de Ciudad Real](https://bop.dipucr.es/) y los perfiles del
contratante remiten a servicios provinciales/de contratación independientes;
no son feeds dedicados del tablón municipal y no se marcan como brechas. El
portal de empleo externo de otras administraciones tampoco se captura.

No se encontró un inventario municipal fiable de proyectos de planeamiento; el
eTablón es una fuente de avisos, no un feed de planeamiento con geometría o
expedientes de proyectos. Por ello `proyectos.enabled: false`. Licencias y
agenda también están desactivadas; `geocode.jitter_missing: false`.

## Implementación, evidencia y validación

El lector consulta el eTablón actual y su archivo con la sesión JSF, sigue el
control de páginas RichFaces cuando existe, y devuelve la unión deduplicada con
empleo, tablón municipal, su detalle y ordenanzas. Mantiene categorías
originales («Empleo público»/«Ordenanzas…» según la página), enlaces de
documentos y fechas solo cuando están expresas. IDs estables incorporan la
fuente y el enlace del documento o de la tarjeta.

Evidencia HTML y salida del runner en `evidence/`: `source_latest.html`,
`source_archive.html`, las cuatro páginas municipales, `anuncios.jsonl` y
`anuncios_state.json`. Captura verificada con
`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`:
32 filas, 32 IDs únicos, cero páginas fallidas y sin truncamiento.

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
-m unittest municipio.test_abenojar -v`: cinco pruebas correctas (metadatos y
fechas, empleo no urbanístico, paginación de dos páginas, avisos enlazados y
categorías de ordenanzas).
