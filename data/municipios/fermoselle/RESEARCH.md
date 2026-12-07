# Fermoselle (49065)

## Fuentes de anuncios

- **Tablón electrónico oficial, Gestiona:** https://fermoselle.sedelectronica.es/board/
- **Sede municipal (inicio):** https://fermoselle.sedelectronica.es/info.0. El inicio publica algunos avisos recientes y enlaza al tablón completo.
- **Web municipal, tablón destacado:** https://fermoselle.es/ayuntamiento/. La propia página indica que allí solo se publican bandos, ordenanzas y comunicaciones de mayor relevancia, y remite a la sede para el resto. Se conserva como enlace útil, pero no sustituye al tablón completo.
- **Solicitudes y trámites municipales:** https://fermoselle.es/solicitudes-y-tramites/, con enlaces a bandos/ordenanzas, perfil del contratante y sede.

El tablón `/board/` es una sede Gestiona activa y accesible sin autenticación. La página inicial mostró 10 filas y un control «Mostrar más»; el lector compartido hizo una llamada AJAX adicional, que devolvió los registros restantes. La captura del 2026-12-06 produjo **13 avisos en 2 páginas (1 clic)**, con `truncated=false` y `complete=true`. Los trece registros conservan título, URL de documento, categoría, procedimiento, expediente y descripción. La fuente acredita fecha de publicación en los 13; sus fechas van de **2026-06-25 a 2026-11-24**. No había fecha de fin en las filas. Los registros nuevos quedan `pendiente` para clasificación posterior.

En el tablón revisado no se encontró enlace a un archivo histórico ni otra lista municipal de avisos. El tablón web de fermoselle.es es expresamente selectivo. No se incorpora el BOP general de Zamora ni la plataforma independiente de contratación: son fuentes externas al tablón municipal y no un espejo municipal dedicado. El [BOP de la Diputación de Zamora](https://www.diputaciondezamora.es/servicios/BOP/bop/) puede consultarse aparte, pero no forma parte de esta captura.

## Planeamiento / proyectos

- **Archivo de Planeamiento Urbanístico y Ordenación del Territorio (PLAU), Junta de Castilla y León:** https://servicios.jcyl.es/PlanPublica/default_plau.do
- **Resultados de Fermoselle (provincia 49, municipio 065):** https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&pager.sortname=fPublicacion&pager.sortindex=-3&provincia=49&municipio=065

PLAU es un registro oficial de instrumentos urbanísticos con fechas de publicación y acuerdo, identificadores y enlaces a los documentos disponibles. Los resultados consultados el 2026-12-06 contenían 9 entradas en una página, 7 atribuidas de forma explícita a Fermoselle (`49065-*`) y 2 documentos supramunicipales; se capturan solo las 7 municipales. El intervalo de fechas de publicación de esos siete registros es **2005-05-10 a 2020-09-14**; las fechas de acuerdo van de **2004-11-16 a 2020-06-30**. Se conservan el libro y el instrumento originales, además de enlaces de índice/archivos cuando el registro los ofrece. No se inventan coordenadas: el archivo no proporciona geometría vinculada para estos expedientes. Se deja `publication_ready=false`.

## Evidencia local y límites

La captura viva y el estado del tablón están en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; los resultados PLAU, en `evidence/proyectos.jsonl`. El tablero refleja los avisos expuestos públicamente en la fecha de captura. No ofrece un archivo histórico visible, así que no se afirma cobertura de avisos ya retirados del tablero.
