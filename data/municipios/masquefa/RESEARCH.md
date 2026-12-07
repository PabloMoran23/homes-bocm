# Masquefa — INE 08119

Verificación en vivo: 7 de diciembre de 2026. El lector capturó los anuncios
directamente del tablón público; `anuncios_state.json` informa `complete: true`.

## Tablón oficial

- La página de transparencia municipal [Tauler d'edictes i anuncis](https://seu-e.cat/ca/web/masquefa/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis)
  enlaza el e-Tauler de AOC en
  [https://tauler.seu.cat/inici.do?idens=811920002](https://tauler.seu.cat/inici.do?idens=811920002).
- El tablón redirige a la aplicación pública de AOC `tauler.seu-e.cat`. Su API
  oficial de lectura expone las páginas sin autenticación: `/api/edictes`;
  `/api/ens/811920002` confirma que el identificador corresponde a Ajuntament
  de Masquefa. La propia ficha institucional declara `amagarHistoric: false`.
- Se recorrieron 36 páginas (25 filas por página, 35 páginas adicionales) y se
  conservaron **891 anuncios únicos**: 19 con estado original `ACTIU` y 872
  `HISTORIC`. La API devolvió `totalEdictes: 891`; no hubo páginas fallidas,
  bucles ni truncamiento. El conjunto cubre las categorías que asigna el tablón,
  sin filtrar por materia, estado ni fecha.
- Todas las filas aportan título, descripción, ID AOC, clasificación original y
  fecha de publicación. Las fechas explícitas abarcan **2015-07-13 a
  2026-12-03**; los finales de exposición se conservan cuando están informados.
  En 393 filas no aparece clasificación de materia; la clasificación completa
  de AOC se preserva igualmente (por ejemplo, tipo de documento). Hay valores de
  materia para Gobierno, Urbanismo, Población, ordenanzas, medio ambiente,
  subvenciones, patrimonio y otras materias. La API de lista no proporciona un
  expediente o procedimiento separado.
- El `url` de cada registro es el detalle oficial de ese anuncio, donde AOC
  presenta su documentación y adjuntos. La API de documentos genera enlaces de
  descarga firmados y temporales; no se guardan como URLs permanentes. El ID del
  registro se deriva del identificador estable de anuncio de AOC.

La sede identifica este e-Tauler como el tablón electrónico municipal único.
No se encontró otro archivo de anuncios municipal independiente. La página
municipal [POUM](https://masquefa.cat/poum/) publica documentación de
planeamiento y enlaza anuncios oficiales concretos. Los documentos individuales
del BOPB/DOGC que replica ese anuncio pueden consultarse desde esa página; no se
captura el BOPB general ni un servicio de contratación ajeno al tablón municipal.

## Planeamiento y otros registros

La página municipal [Aprovació inicial POUM](https://masquefa.cat/poum/) acredita
el acuerdo plenario de aprobación inicial de 2026-02-19 y el período de
información pública hasta 2026-05-20. Se conserva un registro de planeamiento
separado de los anuncios, con la fecha explícita del acuerdo. No se halló en la
fuente geometría municipal vinculable de forma fiable al expediente; no se
inventan coordenadas. Por eso `publication_ready` es falso, la programación está
desactivada y la geocodificación no jitteriza faltantes.

No se verificó un registro público de licencias concedidas; trámites y
solicitudes no se interpretan como licencias.

## Extracción y validación

- `municipio.anuncios_runner.update` con `manifest._output_dir` en `evidence/`:
  `status=ok`, **891** filas, 35 clics/páginas adicionales, `truncated=false`,
  `complete=true`, 891 pendientes de clasificación.
- Evidencia local: `evidence/anuncios.jsonl`, `evidence/anuncios_state.json` y
  `evidence/proyectos.jsonl`.
- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
  -m unittest municipio.test_masquefa`: 3 pruebas correctas. Incluye anuncio no
  urbanístico, recorrido de varias páginas, deduplicación, fechas y POUM sin
  geometría inventada.
