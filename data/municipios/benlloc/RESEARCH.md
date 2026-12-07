# Benlloc: fuentes y cobertura

## Tablón oficial

- La sede electrónica municipal, identificada como «Seu Electrònica Benlloc», presenta el «Tauler d'anuncis»: https://benlloch.sedelectronica.es/info.0
- Tablón consultado por el lector Gestiona compartido: https://benlloch.sedelectronica.es/board/
- La página municipal de transparencia enlaza el mismo Tauler d'Anuncis: https://benlloc.es/transparencia/
- Los anuncios enlazan sus documentos mediante páginas oficiales `https://benlloch.sedelectronica.es/preview-document/<UUID>`.

La sede es una instancia Gestiona; el manifest fija `anuncios.enabled: true` y la URL oficial del tablón. El lector compartido conserva todos los registros que devuelve, incluidas categorías fiscales, normativas, padrón, empleo, contratación y cualesquiera otras que publique la sede. No se aplica filtro por tema, categoría o fecha. La lectura del 2026-12-06 visitó una página (cero clics de «Mostrar más»), capturó cuatro avisos y devolvió `truncated=false` / `complete=true`.

Campos aportados en la lectura: título, URL de vista previa y UUID estable del documento, expediente, procedimiento, categoría original, descripción y fecha explícita de publicación. Los cuatro registros publicados el 2026-12-06 tenían estas fechas y metadatos:

| Fecha | Título | Expediente | Categoría | Procedimiento |
|---|---|---|---|---|
| 2026-12-04 | NOVEMBRE | 24/2026 | Anuncis | Padró Municipal d'Habitants |
| 2026-11-06 | ORDENANZA FISCAL TASA DE RESIDUOS BENLLOC | 829/2026 | Ordenances i reglaments | Disposicions Normatives |
| 2026-11-05 | ANUNCIO BOP 5 NOV 2026 APROBACIÓN INICIAL MODIF OF TASA RECOGIDA RESIDUOS | 829/2026 | Anuncis | Disposicions Normatives |
| 2026-10-30 | Edicte de Notificacio col·lectiva de liquidacions i Anunci de cobranza | 822/2026 | Edictes | Padró Fiscal |

La sede anuncia los avisos que publica el Ayuntamiento, también si remiten a anuncios publicados en el BOP. El BOP general de Castellón y el perfil/plataforma de contratación independiente no son parte de este tablón municipal y no se suman como feeds. La inspección de la navegación y la primera página no mostró un archivo histórico separado; por tanto la lectura cubre los avisos visibles del tablón vigente, no un histórico que no ofrezca la sede. No se ha hallado una réplica municipal oficial adicional alojada por la Diputación.

## Planeamiento y proyectos

No se verificó un inventario municipal fiable y separado de proyectos o planeamiento con expedientes publicables y consulta completa. La web municipal de transparencia enlaza ordenanzas y actas, pero no ofrece un feed de planeamiento; la sede sí conserva íntegramente sus anuncios, incluidos los que puedan referirse a urbanismo. Por ello `proyectos.enabled: false`. Licencias y calendario también quedan desactivados; no se inventan geometrías ni fechas.

## Evidencia local y pruebas

La captura en vivo solicitada se escribió en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` mediante `municipio.anuncios_runner.update`, con `_output_dir` apuntando a `evidence/`. Las pruebas deterministas cubren un aviso de empleo (no urbanismo) y paginación con más de una página del lector Gestiona compartido.
