# Polán (INE 45133)

Investigación y captura verificable: 7 de diciembre de 2026.

## Anuncios oficiales

La captura une dos tablones oficiales del Ayuntamiento y no aplica filtros de tema:

- Tablón vigente de la [Sede Electrónica de Polán](https://aytopolan.sedelectronica.es/board/), plataforma Gestiona. Se usa el lector compartido `municipio.gestiona_board.read_board` a través de `PolanAyuntamientoAdapter.read_anuncios`.
- Archivo paginado del [Tablón de anuncios del portal municipal](https://aytopolan.es/ayuntamiento/tablon-de-anuncios), con enlaces a las páginas individuales de cada anuncio. Es un espejo municipal oficial separado de la sede electrónica y se recorre íntegro.

La ejecución local de `municipio.anuncios_runner.update` escribió evidencia en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`, con `_output_dir` configurado a `evidence/`. Resultado: **318 anuncios únicos** — uno en Gestiona y 317 en el archivo municipal—, `complete: true`, `truncated: false`. Se visitaron la portada del tablón Gestiona, 64 páginas del índice municipal (offsets `start=0,5,...,315`) y las 317 páginas individuales enlazadas. El lector hizo 63 avances de paginación en el archivo; no hubo fallos, topes ni ciclos.

La captura documentada a las `2026-12-07T02:19:00Z` encontró fecha explícita en 296 avisos: **2019-06-18 a 2026-11-05**. Veintidós registros del archivo no publican fecha visible y quedan sin fecha. El registro Gestiona observado incluye fecha de publicación `2026-01-05`, expediente `389/2025`, procedimiento `Calendario Fiscal`, categoría original `Anuncios`, título y descripción; su enlace de documento está en la URL del anuncio. Los registros del archivo conservan título, fecha cuando está publicada, cuerpo íntegro disponible, categoría publicada `Tablón de anuncios`, URL oficial y enlaces del cuerpo. Se capturaron adjuntos directos en 110 registros y otros enlaces publicados en 199. El archivo municipal no expone en todas las entradas expediente ni procedimiento.

Los IDs se derivan de la URL canónica de cada documento/página y mantienen prefijos de fuente. Se preserva todo el contenido capturado como `clase: pendiente`; no se asigna clasificación editorial. La fecha solo se completa a partir de texto de fecha explícito.

### Otras publicaciones oficiales consultadas

- La web municipal mantiene también [Normativa Municipal](https://aytopolan.es/ayuntamiento/normativa-municipal), con documentos de normativa, y remite a la sede. Se conserva como referencia para los enlaces de anuncios, no se trata como un tablón adicional.
- El [Boletín Oficial de la Provincia de Toledo](https://bop.diputoledo.es/) es el boletín provincial general; no es un espejo dedicado exclusivamente al tablón municipal. El [perfil de contratación municipal](https://aytopolan.es/ciudadania/perfil-del-contratante) publica licitaciones como servicio separado. Ambos quedan fuera de la captura del tablón; su exclusión no representa un fallo de la cobertura municipal de anuncios.

## Planeamiento y proyectos

La Junta de Comunidades ofrece el [inventario/visor oficial de planeamiento municipal](https://urbanismo.castillalamancha.es/planeamiento/planeamiento-municipal) y un archivo de [Acuerdos de Expedientes de Urbanismo](https://urbanismo.castillalamancha.es/acuerdos-expedientes?page=223). Se verificó el registro de Polán **“Plan Especial de Reforma Interior del Polígono 34 de las Normas Subsidiarias”**, expediente `001/19 PL`, y su [documento oficial](https://urbanismo.castillalamancha.es/sites/default/files/expedientes/expte_001_19_pl_polan.pdf). La Comisión Provincial de Ordenación del Territorio y Urbanismo de Toledo emitió el informe el **2019-02-13**. El documento describe un informe con consideraciones de tramitación; no acredita aprobación definitiva. Por ello, proyectos queda habilitado y entrega ese expediente como proyecto urbanístico documentado, con `publication_ready: false` y sin geometría inventada.

Cobertura de proyectos limitada al expediente específico verificado en el archivo consultado; no se encontró un inventario municipal completo de licencias ni una exportación completa de todos los acuerdos históricos de Polán. Licencias y calendario quedan desactivados. La sede pública actual no proporcionó un registro de licencias concedidas comprobable.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_polan -v`: 3 pruebas correctas.
- Captura real con `municipio.anuncios_runner.update`: `status: ok`, 318 filas y estado completo.
- Pruebas deterministas cubren un aviso de empleo no urbanístico, paginación de varias páginas, adjuntos/fechas, fallo de página y metadatos del registro de planeamiento.
