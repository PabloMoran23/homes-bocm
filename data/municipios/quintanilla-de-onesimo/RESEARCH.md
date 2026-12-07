# Quintanilla de Onésimo: fuentes oficiales

## Tablón municipal

- Sede electrónica y portada: <https://quintanilladeonesimo.sedelectronica.es/>
- Tablón oficial consultado: <https://quintanilladeonesimo.sedelectronica.es/board/>
- El tablón usa Gestiona. La portada enlaza al mismo tablón; no se encontró un listado separado ni un archivo público de anuncios en la sede. El enlace «Archivo» de la sede abre el trámite «Solicitud de Consulta de Fondos del Archivo», no un archivo de avisos. La respuesta del tablón no mostró el control «Mostrar más» ni enlaces de paginación.
- Captura en vivo solicitada mediante `municipio.anuncios_runner.update`: 2026-12-06. El lector compartido visitó la página inicial y realizó 0 llamadas de paginación; obtuvo 2 anuncios y `truncated=false` (`complete=true`). Se consultaron además las dos páginas de preview para conservar sus PDF descargables. La portada/home, apartado Archivo, HTML del tablón y previews se conservaron en `evidence/sede-home-info.html`, `evidence/sede-archivo-section.html`, `evidence/board-page-1.html` y `evidence/preview-*.html`; el resultado final está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- Anuncios expuestos en la lectura:
  - 2026-12-02 — «A) No hay alegaciones: Anuncio de aprobación definitiva en el BOP»; expediente 328/2026; procedimiento «Modificaciones Presupuestarias»; categoría «Presupuesto»; descripción «Aprobación definitiva modificación presupuestaria Nº 04/2026».
  - 2026-11-26 — «BOCYL-D-23112026-226-31»; expediente 368/2026; procedimiento «Certificados o Informes»; categoría «Anuncios»; descripción «Exposición publica cambio de domicilio permanente y modificación del Artículo 3.1 de los Estatutos Consorcio Ruta Vino Ribera del Duero».
- La sede enlaza también el perfil de contratante de la Plataforma de Contratación del Sector Público: <https://contrataciondelestado.es/wps/poc?uri=deeplink%3AperfilContratante&idBp=Ee2%2BhPfkC1AQK2TEfXGy%2BA%3D%3D>. Es un servicio de contratación separado, no el tablón de anuncios municipal, por lo que queda fuera de esta captura. La portada enlaza asimismo el BOP de Valladolid; el boletín provincial general no se incorpora como tablón municipal. El anuncio presupuestario conserva su documento publicado enlazado desde el tablón.

## Planeamiento municipal

- Fuente oficial verificada: Archivo de Planeamiento Urbanístico y Ordenación del Territorio (PLAU) de la Junta de Castilla y León: <https://servicios.jcyl.es/PlanPublica/default_plau.do>.
- La navegación oficial lista Quintanilla de Onésimo bajo Valladolid (municipio 129) y muestra el INE 47129: <https://servicios.jcyl.es/PlanPublica/lmuni_plau.do?provincia=47>. La ficha específica, con el parámetro público de históricos, es <https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?provincia=47&municipio=129&bIncluirHist=S>.
- El formulario ofrece «Todos los documentos» y «Mostrar históricos». La lectura pidió todos los documentos y activó el histórico. Devolvió 10 registros (9 sin marca de histórico y 1 histórico), sin paginación visible. Se conservaron las páginas de provincia y ficha en `evidence/plau-valladolid.html` y `evidence/plau-quintanilla-onesimo-historicos.html`; la primera respuesta sin históricos está en `evidence/plau-quintanilla-onesimo.html`. Los datos parseados se guardaron en `evidence/proyectos-plau.jsonl`.
- La ficha expone fecha de publicación y fecha de acuerdo para cada uno de los 10 registros. Fechas de publicación observadas: 2023-08-11, 2023-01-03, 2022-07-07, 2022-04-07, 2018-11-21, 2015-08-13, 2015-03-12, 2011-03-17, 2005-05-31 y 1991-01-14. Se conserva el código de categoría y figura/procedimiento PLAU, junto con enlaces a los documentos. Sin geometría de expediente verificada.
- La fuente acredita un registro oficial de planeamiento; por eso `proyectos.enabled=true`. No se encontró un registro de licencias fiable; `licencias.enabled=false`. `schedule.enabled=false` porque no se verificó un feed oficial de calendario.

## Validación

- Pruebas deterministas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_quintanilla_de_onesimo` — 4 pruebas correctas (aviso no urbanístico, paginación compartida, adjunto PDF y metadatos/histórico PLAU).
- Captura real del tablón: `status=ok`, 2 filas, 0 clics, 2 PDFs enlazados, `truncated=false`. El `lector=adapter` llama al lector compartido Gestiona para listado y paginación y añade los enlaces PDF publicados por cada preview. No se hallaron errores ni páginas fallidas en las fuentes configuradas.
