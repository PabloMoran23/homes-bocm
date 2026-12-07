# Villanueva de Duero: fuentes y captura

## Tablón municipal

- Fuente oficial principal: [Tablón de anuncios de la sede electrónica](https://villanuevadeduero.sedelectronica.es/board/), plataforma esPublico Gestiona. Se configuró `anuncios.enabled: true` y se usa el lector compartido `municipio.gestiona_board.read_board`.
- Captura en vivo ejecutada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `_output_dir` apuntando a `evidence/`: `status=ok`, 1 aviso, 0 clics AJAX, `truncated=false`, lectura completa. Evidencia: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- El aviso capturado es «NUMERO DE ELECTORES A 1 DE OCTUBRE DE 2026»; publicación 2026-11-11; categoría original `Anuncios`; procedimiento `Padrón Municipal de Habitantes`; expediente `343/2026`; descripción visible igual al título. La fecha final no está indicada y no se muestra un adjunto separado del documento de vista previa. URL de documento: `https://villanuevadeduero.sedelectronica.es/preview-document/4ca4b4c7-1ff8-4019-ab30-902bec0eeb90`.
- La página del tablón carga 1 registro en la lectura actual y expone búsqueda y el control Gestiona «Mostrar más» para continuar si aparecen más resultados. No ofrece un enlace a archivo histórico en la página revisada. La prueba determinista simula el recorrido de una segunda página con el protocolo AJAX compartido.
- El sitio municipal de transparencia alojado por la Diputación ([Villanueva de Duero en Ayuntamientos de Valladolid](https://villanuevadeduero.ayuntamientosdevalladolid.es/)) enlaza el «Tablón de Edictos» a la misma sede y URL; no expone un segundo listado ni un archivo independiente.
- [Villanueva de Duero Informa en Bandomóvil](https://www.bandomovil.com/villanuevadeduero) es un canal de comunicaciones/noticias municipal con entradas y documentos útiles, pero no se presenta como tablón oficial de edictos ni como espejo específico de ese tablón. Se deja como enlace de consulta y no se mezcla con el tablero oficial.
- El [BOP de Valladolid](https://bop.sede.diputaciondevalladolid.es/) y el perfil de contratante son servicios generales provinciales/independientes; no se incorporan al tablero municipal. Se citan para consulta de publicaciones relacionadas.

## Planeamiento

- Fuente fiable encontrada: inventario oficial [SiuCyL de la Junta de Castilla y León](https://datosabiertos.jcyl.es/web/jcyl/risp/es/urbanismo-infraestructuras/planeamiento-urbanistico/1284870929128.csv), cuya descarga conduce al CSV oficial `https://www.jcyl.es/jcyl/cit/planeamiento_SiuCyL.csv`. El adaptador selecciona por código INE `47218` y preserva el tipo y el año publicados. El registro vigente expuesto allí es `NUM`, año de aprobación `2007`; fecha de actualización del mapa 2026-12-01. No se convierte el año de aprobación en una fecha completa ni se infiere geometría.
- Enlace oficial de mapa del registro: [SiuCyL, municipio 47218](https://idecyl.jcyl.es/siur/index.html?id=47218). Enlace oficial al archivo documental: [PLAU, documentos de Villanueva de Duero](https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&provincia=47&municipio=218). La página consultada del archivo mostró 42 entradas en tres páginas (15, 15 y 12); ese archivo conserva expedientes e instrumentos históricos. El proyecto de salida refleja el instrumento general del inventario SiuCyL, no convierte cada entrada histórica de PLAU en un proyecto activo.
- El adaptador descarga una única hoja CSV completa y produce un registro municipal. Licencias y calendario permanecen desactivados; no se encontró registro municipal fiable de licencias concedidas ni ejecución de obras programada. `geocode.jitter_missing` permanece desactivado.

## Validación

- `python -m unittest municipio.test_villanueva_de_duero`: 3 pruebas correctas (fila SiuCyL, aviso no urbanístico y paginación Gestiona simulada).
- Captura oficial actual no vacía, sin fallos de página ni truncamiento. No hay un feed de avisos separado en el portal de Diputación que requiera union o que marque la cobertura del tablón como parcial.
