# Poio: fuentes y cobertura

## Tablón oficial

- La web oficial del Concello identifica el **Taboleiro de anuncios** y enlaza a la sede electrónica: [Sede electrónica del Concello de Poio](https://concellopoio.gal/sede-electronica/).
- Fuente capturada: [Taboleiro de anuncios de la sede electrónica](https://concellopoio.sedelectronica.gal/board/).
- El tablón es una lista Wicket con botón «Mostrar máis». Se leyó la lista inicial y se siguieron las tres peticiones AJAX con la sesión/cookies del lector compartido: **4 páginas en total**. La lectura en vivo del 2026-12-07 devolvió **30 anuncios**, `truncated=false` y `complete=true`.
- El parser no filtra por tema. La captura incluyó, entre otros, empleo público (7), anuncios (12), órganos de gobierno (4), presupuesto (3), urbanismo (2) y ayudas/subvenciones (2). Las categorías originales se guardan tal como las presenta el tablón y todos los registros quedan `pendiente` de clasificación.
- Los 30 registros tenían título, categoría, procedimiento, descripción, expediente y fecha de publicación explícita. Las fechas de publicación observadas abarcan de **2025-01-13** a **2026-12-04**; no se indicó fecha de fin en los registros leídos. Los enlaces de documento disponibles en la lista son URLs `preview-document` de la sede. No se infirieron fechas adicionales.
- La inspección de la interfaz pública no mostró archivo histórico, enlace de anuncios anteriores ni otro listado/boletín municipal dedicado. El tablón accesible corresponde a los anuncios que la sede expone actualmente; la captura se marca completa respecto de ese listado y sus páginas, no como archivo histórico.

## Otras fuentes y alcance

- La portada municipal enlaza el mismo tablón. Las páginas de noticias municipales ayudan a descubrir avisos, pero no son un segundo tablón oficial y no se incorporaron como feed de anuncios.
- El [BOPPO](https://boppo.depo.gal/es/) es el boletín provincial general, no un espejo municipal dedicado; queda fuera del capture municipal. Se cita como referencia para publicaciones oficiales provinciales.
- El [perfil del contratante](https://contrataciondelestado.es/) es una plataforma general de contratación, no un tablón municipal ni un archivo dedicado; queda fuera del capture de anuncios.

## Planeamiento, licencias y salida normal

- No se verificó un feed público municipal independiente y fiable de proyectos/planeamiento. Los avisos urbanísticos publicados en el tablón sí forman parte de los anuncios capturados. Por esa razón `proyectos.enabled` y `licencias.enabled` permanecen en `false`; no se generan proyectos inventados desde anuncios ni geometrías inferidas.
- `schedule.enabled` queda en `false` y `geocode.jitter_missing` en `false`.

## Verificación local

- `python -m unittest municipio.test_poio`: 2 tests, OK. Los tests comprueban paginación de varias páginas y preservación de un aviso de empleo no urbanístico.
- Captura ejecutada con `municipio.anuncios_runner.update` y `manifest._output_dir` en `evidence/`: 30 filas, 3 clics AJAX, completa. Resultado guardado en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
