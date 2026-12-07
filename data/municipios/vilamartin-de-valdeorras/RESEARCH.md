# Vilamartín de Valdeorras: fuentes oficiales y cobertura

## Fuentes de anuncios consultadas

1. **Taboleiro de anuncios de la sede electrónica**: <https://vilamartindevaldeorras.sedelectronica.gal/board/>. Es la tabla oficial con columnas Documento, Expediente, Procedemento, Categoría, Descrición y Data de Publicación. En la lectura del 2026-12-06 devolvió seis filas en una página, cada una con una página pública de documento y un PDF visible en su vista previa. La página no presentó enlaces de paginación ni un archivo histórico. No se usaron filtros de fecha, categoría o texto.
2. **Procedimientos en exposición pública del portal municipal**: <https://nuevo.vilamartindevaldeorras.es/procedimentos-en-exposicion-publica/>. La página identifica un procedimiento vigente: “Ordenanza Municipal de Prevención e Control de Incendios”. No publica fecha de inicio o publicación ni un enlace de documento; por eso la fecha queda vacía y la página fuente se conserva como enlace. El procedimiento se añade a la unión del tablón.

Se revisaron además los apartados municipales [Bandos](https://nuevo.vilamartindevaldeorras.es/bandos/), [Plenos y Actas](https://nuevo.vilamartindevaldeorras.es/plenos-y-actas/), [Normativa](https://nuevo.vilamartindevaldeorras.es/normativa/) y [PXOM](https://nuevo.vilamartindevaldeorras.es/pxom/). Bandos y Plenos y Actas se identifican como secciones en construcción, sin publicaciones expuestas. Normativa es un inventario de normas vigentes, no un tablón ni un archivo de anuncios. PXOM enlaza el inventario oficial de planeamiento de SIOTUGA. No se encontró un archivo histórico independiente del tablón. El [Perfil de Contratante](https://vilamartindevaldeorras.sedelectronica.gal/contractor-profile-list) es un servicio de contratación separado y no se incorporó como tablón de anuncios.

## Captura real

Lectura realizada mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`:

- Estado: `ok`; 7 registros, todos `clase: pendiente`.
- Tablón: 6 registros, 1 página, 0 clics de paginación. La página anunció seis filas; no había paginador ni archivo visible. `truncated: false` y `complete: true` describen las páginas oficiales expuestas en esta lectura.
- Exposición pública municipal: 1 procedimiento vigente; la página acredita que está en curso pero no proporciona fecha. La fecha se deja vacía.
- Unión: 7 IDs estables y únicos. Las seis vistas previas de la sede exponen un PDF cada una; los enlaces se conservan como adjuntos. El anuncio de exposición pública no ofrece adjunto.
- Fechas de publicación del tablón: 2026-12-02, 2026-11-27, 2026-11-26, 2026-09-28, 2025-11-10 y 2025-01-10. Son las fechas expresamente mostradas por la sede.
- Categorías originales: Anuncios (2), Bandos (2), Axudas e Subvencións (1) y Ordenanzas e regulamentos (1). Los procedimientos originales se mantienen, incluidos Procedemento Xenérico y Concesión de Subvencións.
- El anuncio no urbanístico usado también por las pruebas es “Convocatoria Asamblea Extraordinaria”, expediente 29/2026, categoría Anuncios, procedimiento Procedemento Xenérico, fecha 2026-12-02.
- No se observó una denegación de acceso ni fallos de páginas en esta lectura. La limitación comprobable es que la fuente no ofrece en la página consultada un archivo histórico, de modo que no se afirman anuncios retirados que no estén expuestos actualmente.

## Planeamiento / salida de proyectos

El portal municipal [PXOM](https://nuevo.vilamartindevaldeorras.es/pxom/) enlaza el [inventario municipal SIOTUGA de Vilamartín de Valdeorras](https://siotuga.xunta.gal/siotuga/inventario.php?inv=1&idconcello=32088). La consulta oficial de instrumentos con ámbito 32088 devolvió cuatro instrumentos vigentes cuyo ámbito publicado incluye el municipio: Directrices de ordenación do territorio, 1ª Revisión do Plan Forestal de Galicia, plan sectorial de RETEGAL y Proxecto sectorial del Parque Eólico de Cernego. La consulta específica de planeamiento municipal devolvió además el PXOM, registro 27853, “PLAN XERAL DE ORDENACIÓN MUNICIPAL”. Se conservan los cinco registros en la salida normal de proyectos.

- Aprobación definitiva: 2013-12-13.
- Publicación en DOG: 2013-12-26.
- Publicación en BOP: 2014-01-30.
- El PXOM específico no devuelve campo de estado; los otros cuatro instrumentos indican `vixente` en el inventario general.
- Incidencia jurídica publicada: afectado por resolución del 2015-08-24 que da publicidad a la parte dispositiva de la sentencia 262/2015 del TSXG.
- SIOTUGA no devolvió geometría del plan o de los instrumentos en estas consultas. No se inventan coordenadas.

No se verificó un registro público de licencias concedidas; `licencias.enabled` queda desactivado. No se verificó un calendario municipal de sesiones; `schedule.enabled` queda desactivado. `geocode.jitter_missing` permanece en `false`.

## Evidencia local conservada

En `evidence/` se guardaron las respuestas HTML del tablón, de exposición pública, de PXOM, del inventario SIOTUGA y las seis páginas de vista previa de documentos. También están las respuestas JSON de los instrumentos SIOTUGA y del PXOM, `anuncios.jsonl`, `anuncios_state.json` y `proyectos.jsonl` de las capturas locales. La prueba de parser se ejecuta con:

```sh
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_vilamartin_de_valdeorras
```

Resultado: 5 pruebas correctas, incluyendo un anuncio no urbanístico y recorrido/deduplicación de páginas múltiples.
