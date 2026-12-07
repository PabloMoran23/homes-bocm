# Alcàntera de Xúquer: fuentes municipales

## Tablón oficial

Fuente primaria: [Anuncios publicados](https://alcanteradexuquer.sede.dival.es/tablondeanuncios/default.aspx), tablón oficial de la sede electrónica del Ajuntament, alojada en Sedipualb@/Diputació de València. La lista muestra todas las áreas en conjunto (contratación pública, gestión tributaria, intervención, padrón, personal, secretaría, subvenciones y urbanismo); no se aplican filtros de área, texto ni fecha.

Se consultó también el [Histórico de anuncios retirados](https://alcanteradexuquer.sede.dival.es/tablondeanuncios/default.aspx?pub=false), accesible desde la navegación del tablón. Tiene ocho páginas y el selector ASP.NET `ddlPaginaAnuncios`; la lectura envía el formulario público de paginación y recorre las ocho. La [suscripción RSS](https://alcanteradexuquer.sede.dival.es/tablondeanuncios/tablon_rss.aspx) publica los 20 anuncios más recientes y solapa con la lista principal, por lo que no agrega registros históricos. No apareció otro archivo de tablón municipal independiente.

## Captura y campos

Captura en vivo realizada el 2026-12-06 mediante `municipio.anuncios_runner.update` con `manifest._output_dir = evidence/`:

- 1 página de anuncios vigentes: 26 registros.
- 8 páginas del histórico: 222 registros adicionales.
- 248 detalles de anuncio consultados; 248 IDs únicos, cero páginas fallidas; `truncated=false`.
- Fechas de exposición publicadas: 248 inicio y 248 fin; rango de inicio 2021-11-10 a 2026-12-03. Se conservan como `fecha_publicacion`/`fecha_fin`, con ISO `YYYY-MM-DD`.
- 248 registros incluyen adjunto oficial con enlace absoluto. Los detalles no exponen etiquetas estructuradas de expediente, categoría, procedimiento o descripción en la vista pública revisada; no se inventan.
- La captura está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; los avisos conservan `clase: pendiente`.

Páginas de listado visitadas: página vigente y páginas 1–8 del histórico (8 solicitudes públicas de paginación). Además se consultaron los 248 detalles y el RSS. Los anexos PDF se enlazan, pero no se descargan.

## Planeamiento y otras fuentes

El portal municipal [alcanteradexuquer.es](https://alcanteradexuquer.es/) no respondió en la comprobación directa. Hay expedientes individuales de planeamiento indexados en el [DOGV](https://dogv.gva.es/), y la Generalitat mantiene una consulta de planificación por municipio ([VAERSA](https://desarrollo.vaersa.org/Planificacion/DetallePlanesMunicipio/292)); no se verificó un inventario municipal completo y actualizable de instrumentos/proyectos en una fuente pública fiable. Por eso `proyectos.enabled=false`. Los avisos de urbanismo que sí publica el ayuntamiento quedan cubiertos por el tablón vigente e histórico. No se captura el BOP provincial general ni una plataforma separada de contratación.

## Verificación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_alcantera_de_xuquer` pasa (2 pruebas): aviso no urbanístico y continuación a página siguiente. Captura en vivo: 248 filas, completa.
