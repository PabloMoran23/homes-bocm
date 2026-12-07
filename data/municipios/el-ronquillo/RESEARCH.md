# Investigación de fuentes: El Ronquillo (41083)

## Tablón municipal oficial

- La web municipal enlaza a la sede electrónica y esta identifica «Tablón de anuncios» como servicio destacado: <https://sede.elronquillo.es/>.
- Lista capturada: Sistema de Tablón Electrónico de Edictos, municipio INE 41083, <https://sede.elronquillo.es/tablon-1.0/do/entradaPublica?ine=41083>.
- Es un tablón específico municipal, alojado en la sede oficial. Su tabla pública contiene referencia, categoría/asunto, título/extracto, origen, fecha de publicación, fecha de caducidad y URL para obtener el anuncio. El acceso público no pidió autenticación.
- El lector recorre todos los enlaces explícitos de páginas siguientes y deduplica por referencia municipal estable. No aplica filtros por categoría, título o fecha. Si hay error de página, redirección fuera de la sede, ciclo o límite de páginas, marca la lectura truncada.
- La sede presenta campos para filtrar por fechas y asunto, pero en la lectura comprobada no presenta un archivo histórico separado ni paginación activa. No se halló un listado público de anuncios caducados. Se captura el listado completo que el tablón expone actualmente; no se infiere que incluya anuncios retirados.
- Captura live local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Una página visitada, cero páginas siguientes (`clicks: 0`), 1 registro, estado `complete: true`, sin error. Anuncio no urbanístico: «LISTA PROVISIONAL DE CANDIDATOS A JURADO», categoría original `Bandos`, origen `AYUNTAMIENTO DE EL RONQUILLO`, referencia 381, publicación `2024-10-21`, caducidad `2026-12-31`. El tablón no ofrece expediente ni procedimiento para este registro; URL del documento: <https://sede.elronquillo.es/tablon-1.0/servlet/obtenerAnuncio?idAnuncio=RklMRSM0MTA4MyMzODE=>.
- Los anuncios indexados por buscadores con caducidad ya vencida no aparecieron en la respuesta actual, que confirmó un registro; no se presentan como capturados. No existe alternativa oficial archivística identificada para esos avisos.

## Fuentes relacionadas, fuera de la captura de anuncios

- El BOP de Sevilla y el BOJA figuran enlazados desde la sede. Son boletines generales y no se incorporan como si fueran el tablón municipal: <https://bopsevilla.dipusevilla.es/> y <https://www.juntadeandalucia.es/boja/>.
- La sede también enlaza a Contratación Electrónica de la Diputación / Licyt@l. Es un servicio de contratación independiente y queda fuera de esta captura general de anuncios: <https://sedeelectronicadipusevilla.es/LicytalSede/jsp/index.faces?cdir=S&cif=P4108300G&tipoAnuncio=L>.
- La web municipal tiene noticias, ordenanzas consolidadas y páginas informativas, pero no se identificaron como listados oficiales adicionales de anuncios o edictos. La página municipal de ordenanzas es <https://www.elronquillo.es/es/ayuntamiento/ordenanzas/>.

## Planeamiento y proyectos

- El Ayuntamiento enlaza «Nuevo PBOM El Ronquillo» desde su página del área de Urbanismo: <https://www.elronquillo.es/es/ayuntamiento/delegaciones/detalle/Urbanismo-Medio-Ambiente-Obras-y-servicios/>.
- El portal municipal dedicado al PBOM mantiene la fase de tramitación y enlaza su archivo de documentos: <https://elronquillo.nuevoplan.es/> y <https://elronquillo.nuevoplan.es/documentos/>. En la comprobación indica fase 3 y lista documentos de las fases 1, 2 y 3. La lectura del inventario consultó 2 páginas y devolvió 1 registro del PBOM con 9 documentos publicados. Es un feed verificable de planeamiento; por eso `proyectos.enabled: true` y el adaptador conserva ese registro con sus documentos. No se asigna fecha ni geometría no documentada. `publication_ready` se mantiene en `false` porque el feed no aporta geometría de proyectos.
- El portal de participación del PBOM no es la fuente de anuncios generales; los avisos formales siguen en el tablón de la sede.
- No se verificó un registro público de licencias concedidas (`licencias.enabled: false`). No hay ejecución programada en una página del proyecto verificada (`schedule.enabled: false`); `geocode.jitter_missing: false`.

## Validación

- `python -m unittest municipio.test_el_ronquillo`: 3 pruebas correctas. Incluye anuncio laboral no urbanístico, fechas explícitas, paginación de dos páginas y fechas inválidas sin inventar datos.
- Captura live ejecutada mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`; obtuvo avisos y marcó el estado completo.
