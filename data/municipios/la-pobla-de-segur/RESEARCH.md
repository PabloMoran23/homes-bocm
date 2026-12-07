# La Pobla de Segur: fuentes y captura

## Tablón municipal

La sede electrónica de l'Ajuntament enlaza su «Tauler d'edictes» con el e-TAULER de l'AOC. La página pública del AOC identifica el organismo mediante el código `2517130008` y ofrece anuncios activos y el archivo histórico.

- [Entrada municipal al Tauler d'edictes i anuncis](https://seu-e.cat/ca/web/lapobladesegur/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis)
- [e-TAULER público del Ajuntament](https://tauler.seu.cat/inici.do?idens=2517130008) (redirige a `tauler.seu-e.cat`)
- [API pública paginada del e-TAULER](https://tauler.seu-e.cat/api/edictes?page=0&size=10&sort=dataPublicacioEfectiva%2Cdesc&ens=2517130008&locale=ca)
- [Página oficial del anuncio](https://tauler.seu-e.cat/detall?idEns=2517130008&idEdicte=662998) y [evidencia firmada del anuncio](https://tauler.seu-e.cat/api/edictes/662998/evidencia?ens=2517130008)

La sede antigua de Gestiona también fue comprobada: [su ruta `/board/`](https://lapobladesegur.eadministracio.cat/board/) responde con una página que dice «La página solicitada se encuentra deshabilitada en estos momentos» (HTTP 200). La página municipal de AOC enlaza el e-TAULER operativo, que es la alternativa oficial consultada. No se encontró una segunda lista de anuncios distinta en la sede deshabilitada.

La captura del e-TAULER se hizo el `2026-12-05T23:47:17Z` mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` dirigido a `evidence/`. La API anunció 894 resultados; se visitaron 90 páginas (primera página y 89 avances), hasta alcanzar el total, sin repetir identificadores ni fallar páginas. El lector combinó cada registro de lista con sus datos de detalle y la evidencia electrónica pública. El estado guardado indica `complete: true`, `rows: 894` y `clicks: 89`.

| Dato de origen | Captura |
| --- | ---: |
| Anuncios del archivo y tablón actual | 894 |
| Estado original `ACTIU` / `HISTORIC` | 72 / 822 |
| Fecha de publicación explícita | 894; `2017-02-14` a `2026-12-04` |
| Fecha de retirada explícita | 851; `2018-12-31` a `2027-12-03` |
| Expediente en evidencia electrónica | 894 |
| Nombre del archivo en evidencia electrónica | 894 |
| Enlaces de adjuntos | 895 |
| Errores de detalle/evidencia | 0 |

Se conservaron título, descripción, fechas, expediente, archivo, los campos originales de clasificación/procedencia y estado, los identificadores de adjuntos y sus URL oficiales. No se aplicaron filtros por materia, categoría ni fecha. Entre las categorías de origen aparecen, entre otras, recursos humanos, urbanismo, ordenanzas, contratación pública, medio ambiente y economía. Las capturas normalizadas están en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; los avisos quedan como `pendiente` para clasificación posterior.

Como referencias adicionales, el [BOP de Lleida](https://ebop.diputaciolleida.cat/bop/) es una gaceta provincial general y la sección municipal de [contractes, convenis i subvencions](https://seu-e.cat/ca/web/lapobladesegur/govern-obert-i-transparencia/contractes-convenis-i-subvencions) enlaza el perfil de contratante y otros registros. Son fuentes útiles separadas del tablón municipal.

## Planeamiento y proyectos

El portal de transparencia municipal enlaza a los registros de planeamiento de la Generalitat: [Planejament urbanístic](https://seu-e.cat/ca/web/lapobladesegur/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic). El RPUC permite consultar instrumentos vigentes de los municipios catalanes y expone una búsqueda pública paginada. Se configuró `proyectos.enabled: true` y se conserva el resultado completo de la consulta municipal por código `25171`, sin filtrar los registros que el propio RPUC devuelve para otros municipios o ámbitos territoriales.

- [Consulta municipal del RPUC](https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?municipiSel=25171&reqCode=cerca)
- [Interfaz pública actual del RPUC](https://planejamenturbanisme.territori.gencat.cat/rpucportal/)
- [Consulta de planeamiento por código municipal](https://dtes.gencat.cat/RPUC-portal/rest/consulta/avancada?municipi=25171&idioma=ca&firstRecord=0&rpp=100)
- [Mapa Urbanístic de Catalunya para el municipio](https://dtes.gencat.cat/muc-visor/AppJava/home.do?municipi=25171%26set-locale=ca)

La ejecución de `backfill_proyectos` produjo 39 registros: 32 identificados por RPUC como La Pobla de Segur y 7 asociados que el resultado de esa consulta muestra con otros municipios. Los registros contienen título, tipo de instrumento, expediente, fechas de publicación/aprobación cuando están disponibles y 2.996 referencias de documentos del RPUC. Hay fecha de publicación en 36 registros y de aprobación en 35; no hubo fallos de detalle. La búsqueda consultada no aporta geometría, así que los proyectos indican `publication_ready: false` y coordenadas vacías. La captura de referencia está en `evidence/proyectos.jsonl`.

No se verificó un registro público separado de licencias concedidas ni un calendario municipal legible; por ello `licencias.enabled` y `schedule.enabled` siguen desactivados. La geocodificación de datos sin coordenadas no añade jitter.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_la_pobla_de_segur` ejecutó 2 pruebas: lectura de avisos de más de una página, inclusión de un aviso no urbanístico, preservación de fechas/clasificaciones/expediente/archivo e IDs estables.
