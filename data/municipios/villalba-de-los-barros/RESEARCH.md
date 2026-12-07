# Villalba de los Barros — fuentes oficiales y cobertura

## Fuentes consultadas

- **Tablón de anuncios de la sede electrónica (Gestiona):** <https://villalbadelosbarros.sedelectronica.es/board/>. Fuente municipal primaria. Se usa `municipio.gestiona_board.read_board`; el lector sigue «Mostrar más» cuando está presente. En la lectura del 2026-12-06 devolvió 5 anuncios y no indicó más páginas.
- **Archivo de Villalba de los Barros Informa (BandoMovil):** <https://www.bandomovil.com/villalbadelosbarros>. La portada municipal enlaza el servicio Bando Municipal para recibir información local. El canal ofrece un archivo público municipal paginado (`web.php?municipio=villalbadelosbarros&pag=N`) con avisos, bandos, empleo, fiestas, servicios y otros contenidos publicados por el Ayuntamiento. Se incluye todo su archivo porque es un canal municipal oficial enlazado desde la web municipal, no se filtra por tema.
- **Web municipal:** <https://villalbadelosbarros.es/>. Enlaces útiles: sede electrónica, actas, perfil del contratante y el canal de información BandoMovil. No se encontró una página distinta que se identifique como boletín o archivo municipal oficial de edictos.
- **Perfil del contratante:** accesible desde la web municipal y publicado en la Plataforma de Contratación del Sector Público. Se deja fuera: es un servicio de contratación independiente, no un tablón municipal ni un espejo dedicado del tablón. El BOP de Badajoz también queda fuera por ser el boletín provincial general.

## Captura en vivo

Lectura realizada el **2026-12-06** mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` establecido en `evidence/`. El resultado local se conserva en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

- Gestiona: **5 registros**, una página; sin paginación pendiente en la respuesta. IDs/documentos, URL de previsualización, títulos, categoría original, fecha, expediente y procedimiento se conservaron cuando figuraban en las filas.
- BandoMovil: se visitaron **14 páginas** (`/villalbadelosbarros` para la primera, `pag=2` a `pag=13`, y `pag=14` como página vacía de cierre). Las páginas 1–12 contenían 25 fichas cada una, la página 13 contenía 13 y la 14 ninguna: **313 fichas** archivadas.
- Unión final después de deduplicar IDs repetidos: **318 avisos**, 313 del archivo BandoMovil y 5 del tablón Gestiona. Todos tienen fecha de publicación documentada; intervalo **2019-07-17–2026-11-25**. Hay 280 enlaces adjuntos en 246 avisos; 5 registros del tablón incluyen expediente y procedimiento explícitos. Las categorías de BandoMovil se conservan tal cual (entre otras: Info General, Empleo, Fiestas, Obras, Servicios Sociales, Deportes, Educación, Turismo, Actividades infantiles y Cultura); Gestiona aporta la categoría original «Anuncios».
- `anuncios_state.json` indica `complete: true`, `truncated: false` y 318 filas. La captura quedó marcada como pendiente de clasificación por el pipeline compartido.

La sede muestra los anuncios vigentes; su respuesta observada no ofrecía un archivo histórico separado. El archivo municipal de BandoMovil amplía la cobertura histórica hasta julio de 2019. No se afirma cobertura del BOP general, del perfil de contratación independiente, de las publicaciones de la web que no sean tablón/boletín ni de canales sociales ajenos a estas fuentes.

## Planeamiento, licencias y agenda

No se verificó un feed municipal fiable de planeamiento ni un inventario oficial de expedientes de planeamiento, por lo que `proyectos.enabled` queda en `false`. Las referencias a urbanismo que puedan aparecer entre los avisos se capturan como anuncios, no se convierten en proyectos sin un feed verificable. `licencias.enabled` y `schedule.enabled` quedan en `false`; no se publica jitter para coordenadas ausentes.
