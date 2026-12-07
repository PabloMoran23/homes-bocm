# Ayerbe: fuentes y captura

## Tablón oficial

- [Tablón electrónico de anuncios](https://ayerbe.sedipualba.es/tablondeanuncios/default.aspx): listado de publicaciones vigentes. La sede identifica como titular al Ayuntamiento de Ayerbe.
- [Archivo de anuncios publicados](https://ayerbe.sedipualba.es/tablondeanuncios/default.aspx?pub=false): listado histórico con selector de cuatro páginas. Se consultó también [RSS oficial](https://ayerbe.sedipualba.es/tablondeanuncios/tablon_rss.aspx), que replica las tres publicaciones vigentes y no aporta un histórico adicional.
- Los anuncios enlazan a fichas oficiales `anuncio.aspx?id=…`; la ficha expone el código y fecha de exposición y documentos asociados. No hay un campo público visible de categoría o procedimiento en las fichas observadas. Se conserva el texto de la ficha como descripción y no se infieren categorías.
- Evidencia cruda de las listas y RSS, más `anuncios.jsonl` y `anuncios_state.json` de la ejecución: `evidence/`.

## Resultado y cobertura

Captura en vivo mediante `municipio.anuncios_runner.update` el 2026-12-06. Se escribieron 33 avisos únicos (3 del listado vigente y 30 del primer listado del archivo), todos con identificador estable basado en el código oficial. La respuesta incluyó títulos, URL de ficha y fechas de exposición cuando estaban publicadas; en este lote las fechas de inicio cubren 2026-03-31 a 2026-11-30 y los finales explícitos se preservan. Hay avisos de bando, servicios municipales, plenos, vivienda y empleo, entre otros; no se aplican filtros temáticos.

Páginas visitadas: lista vigente (una página), archivo página 1 de 4, RSS vigente, y las 33 fichas de anuncio. El selector anuncia cuatro páginas, pero el postback público solicitado para la página 2 devuelve de nuevo los mismos 30 códigos de la página 1. Para no declarar falso que el archivo quedó completo, el adaptador marca `truncated: true` y `anuncios_state.complete: false`. Las páginas 2–4 requieren resolver el mecanismo de postback de Sedipualba; el contenido histórico posterior no está cubierto todavía. La ficha de página y el selector fueron accesibles, por lo que no se trata de una denegación de acceso.

## Planeamiento

No se encontró un inventario municipal consultable y mantenido de expedientes de planeamiento que pueda servir como feed normal de proyectos. El [BOA publica la modificación aislada n.º 4 del PGOU de Ayerbe](https://www.boa.aragon.es/cgi-bin/EBOA/BRSCGI?CMD=VEROBJ&MLKOB=1451683010808&type=pdf#page=1), útil como referencia urbanística oficial, pero es una publicación puntual dentro del boletín general de Aragón y no un feed municipal dedicado. Por ello `proyectos.enabled` permanece desactivado; la publicación permanece capturada en el tablón si aparece allí. No se consultan como parte de esta captura el BOP general de Huesca ni una plataforma separada de contratación.

Licencias y programación permanecen desactivadas; no se ha verificado un registro público fiable de licencias concedidas ni una programación municipal que configurar. La geocodificación no añade jitter a coordenadas ausentes.
