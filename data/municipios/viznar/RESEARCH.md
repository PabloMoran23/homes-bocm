# Investigación de fuentes — Víznar

## Cobertura y fuentes

- Anuncios municipales: [sección oficial Anuncios](https://viznar.es/participacion/anuncios/). El listado contiene registros de la sección `ANUNCIOS`; se siguen páginas enlazadas como siguiente y las fichas enlazadas para recuperar fechas, documentos y adjuntos. No se filtra por tema.
- Espejo/tablero dedicado: el menú oficial enlaza [Tablón de anuncios](https://viznar.es/ayuntamiento/tablon-de-anuncios-00001), que redirige a [G·TABLÓN, P.T. de Víznar](https://moad.dipgra.es/moad/Gtablon_web-moad/index.htm?codOrganismo=PT189), alojado por Diputación de Granada. La interfaz se carga como JSF/RichFaces. En la lectura pública realizada el 7 de diciembre de 2026 no se obtuvieron filas de anuncios desde el HTML; la navegación de la bandeja llegó a una vista con `No hay ningún registro`, pero no se pudo verificar si era un estado vacío global o una vista sin consulta. Se considera cobertura parcial por no poder verificar el archivo histórico del tablero desde su salida HTML pública.
- No se incluye el BOP general de Granada ni el perfil de contratante separado, porque son servicios provinciales/contratación ajenos al tablón municipal. Pueden ser útiles: [BOP de Granada](https://bop.dipgra.es/) y [perfil del contratante municipal](https://viznar.es/ayuntamiento/perfil-del-contratante/).
- Planeamiento: [página municipal de Urbanismo](https://viznar.es/ayuntamiento/plan-de-ordenacion-urbana/) publica el PGOU de Víznar y documentos gráficos; enlaza además al [portal de planeamiento de la Junta de Andalucía](https://ws132.juntadeandalucia.es/situaciones/). Se genera un inventario documental aparte de anuncios. No hay geometría ni calendario de ejecución verificados.

## Captura local

Lectura realizada con `municipio.anuncios_runner.update` y `manifest._output_dir` apuntando a `evidence/`.

- Listado municipal: 1 página visitada (el listado indica 1 página total); 1 aviso encontrado en la sección Anuncios.
- Ficha: 1 URL visitada; el aviso es “Fiestas de San Blas del 30 de enero al 3 de febrero del 2026”, categoría original `Anuncios`, publicado el 2026-01-12. La ficha no aporta descripción ni expediente; enlaza el PDF indicado en `evidence/anuncios.jsonl`.
- G·TABLÓN: URL oficial consultada como fuente de contraste; sin filas públicas recuperables (bandeja vacía al momento de la verificación). No hay filtrado por categoría o fecha.
- La lectura del G·TABLÓN fue accesible y mostró la bandeja sin registros, pero la interfaz JSF y su archivo histórico no quedaron verificables desde la salida HTML. El lector marca `truncated: true` / `complete: false` para no afirmar que se capturaron todos los registros de ese espejo.
- Resultado guardado en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: 1 registro, 0 clics/páginas adicionales, fecha disponible 2026-01-12, adjunto PDF, clase `pendiente`.
- El inventario de planeamiento produjo 18 enlaces oficiales (PGOU y planos/documentos). No se encontraron fechas de publicación explícitas para dichos enlaces, por lo que no se asignaron fechas.

La captura de anuncios es independiente del inventario de planeamiento. No se encontró un registro público fiable de licencias concedidas ni calendario municipal de obras; por eso `licencias.enabled` y `schedule.enabled` están desactivados.
