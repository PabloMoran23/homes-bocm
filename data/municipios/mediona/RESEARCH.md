# Mediona: fuentes oficiales y cobertura

## Anuncios y edictos

La sede electrónica municipal identifica el e-TAULER como el tablón de anuncios y edictos: [sede de Mediona](https://seu-e.cat/ca/web/mediona). La ordenanza municipal de administración electrónica define el Tauler d'Edictes electrònic como medio oficial, único para todo el ayuntamiento. El sitio municipal también ofrece un acceso directo al mismo tablero: [Tauler d'anuncis](https://tauler.seu.cat/inici.do?idens=812280001). El enlace resuelve a la aplicación pública de AOC en `tauler.seu-e.cat`.

El lector consulta el API público del e-TAULER, sin iniciar sesión: listado `POST /api/edictes` y detalle `GET /api/edictes/{id_edicte}` en `https://tauler.seu-e.cat`. Lee el estado `1` (vigentes) y estado `2` (archivo histórico), con todas las categorías, lotes de 100 y paginación hasta el total publicado. El estado `0` representa elementos no publicados y queda fuera de las publicaciones públicas. Para cada aviso consulta el detalle y conserva categorías/clasificaciones originales, tags, descripción, fechas, identificador estable, referencias y enlaces al documento electrónico cuando están expuestos. Los enlaces a documentos se resuelven desde `/api/documents/{uuid}/info?ens=812280001`.

### Captura local verificada

Ejecución de `municipio.anuncios_runner.update` el 2026-12-06 UTC, con `manifest._output_dir` establecido en `evidence/`:

- 302 anuncios vigentes y 473 anuncios del archivo histórico; 775 registros deduplicados.
- 9 páginas de lista visitadas (4 vigentes y 5 históricas), más 775 consultas de detalle. Tamaño de página configurado: 100.
- Fechas de publicación expresas: 775/775, entre `2015-02-12` y `2026-12-03`. Fecha de retirada expresa: 468/775.
- Clasificaciones originales: 775/775; descripción: 775/775; procedimiento/procedencia: 703/775; referencia de documento: 775/775. Los registros con más de una clasificación conservan todas, incluidas las categorías de personal, normativa, contratación, subvenciones, urbanismo y otras.
- `anuncios_state.json` informa `complete: true`, `rows: 775`, `clicks: 9`; el lector no detectó fallos, páginas truncadas ni duplicados. Las respuestas API aportan identificador y metadatos estructurados; los adjuntos con URL directa solo se incluyen cuando el detalle los publica.
- Artefactos de evidencia: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

No se incluyen el BOP de Barcelona general ni servicios de contratación separados, porque no son el tablón municipal ni un archivo dedicado de publicaciones municipales. No hay motivo para considerar incompleta la captura por esas fuentes ajenas al alcance. La sede menciona además que el tablón complementa las notificaciones del [Tablón Edictal Único del BOE](https://www.boe.es/notificaciones/); no es un espejo municipal del tablero y no forma parte de este conjunto.

## Planeamiento y proyectos

El portal de transparencia de la sede mantiene el feed municipal de [Planejament urbanístic](https://seu-e.cat/es/web/mediona/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic). Publica el registro POUM con aprobación `2012-06-10`, publicación `2013-01-12`, expediente `2009/035861/B`, publicación DOGC núm. 6296 y enlace a [documentación urbanística municipal](https://mediona.cat/ordenacio-urbanistica/). Se habilita `proyectos.enabled: true` y el adaptador emite este registro como proyecto municipal, distinto de los anuncios capturados.

El portal recomienda también el [Registre de planejament urbanístic de Catalunya (RPUC)](https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&municipiSel=08122) y el [Mapa urbanístic de Catalunya (MUC)](https://dtes.gencat.cat/muc-visor/AppJava/home.do?municipi=08122&set-locale=ca). El feed municipal verificado documenta el POUM, pero no ofrece geometría; por eso el registro conserva `lat`, `lon` y `geometry` vacíos y marca `publication_ready: false`. Las licencias y el calendario permanecen desactivados: no se verificó un registro público fiable de licencias concedidas ni una fuente oficial de programación.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_mediona` pasa. Las pruebas cubren aviso no urbanístico, paginación entre páginas y estados, fechas y metadatos originales, y el registro de planeamiento sin coordenadas inventadas.
