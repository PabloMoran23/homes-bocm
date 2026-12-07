# Bell-lloc d'Urgell: fuentes municipales

## Captura de anuncios

- **Tablón municipal oficial:** [https://bell-lloc.eadministracio.cat/board/](https://bell-lloc.eadministracio.cat/board/)
- **Inicio de la sede:** [https://bell-lloc.eadministracio.cat/](https://bell-lloc.eadministracio.cat/). La sede identifica el servicio como «Tauler d'anuncis» y el HTML identifica esPublico Gestiona; el inicio respondió con una redirección circular durante esta revisión, pero el tablón y las fichas públicas respondieron correctamente.
- **Lector:** Gestiona compartido (`municipio.gestiona_board.read_board`), usando la URL oficial `/board/`. Lee las filas sin filtrar categoría, materia ni fecha y conserva los identificadores de documento de la sede.
- **Páginas de la captura del 2026-12-06:** una página HTML del tablón; 0 peticiones «Mostrar más»; 7 avisos. El lector devolvió `truncated=false` y la ejecución de `municipio.anuncios_runner.update` escribió `complete=true`, `rows=7` en `evidence/anuncios_state.json`.
- **Metadatos expuestos:** los siete tienen título, URL pública de vista previa, expediente, procedimiento, categoría original (`Anuncis`), descripción y fecha explícita de publicación. No se encontró fecha de fin ni una columna de adjuntos en la lista. Las vistas previas son enlaces públicos individuales; la muestra revisada ofrece la copia descargable mediante una acción Wicket con URL temporal, no como enlace estable en la fila.
- **Fechas publicadas en esta lectura:** tres avisos con `2026-12-01`, uno con `2026-11-19` y tres con `2026-11-17`.
- **Archivo y fuentes auxiliares:** el tablón expuesto no tiene enlace de archivo histórico ni mostró un control de paginación en esta lectura. La captura es completa para la lista pública actual que sirve la sede; no se afirma cobertura histórica de anuncios ya retirados. Se revisó el [perfil municipal de CIDO](https://cido.diba.cat/el-meu-municipi/25048/bell-lloc-durgell), que agrega fichas de normativa local y contratación procedentes de distintos canales oficiales. No es un espejo del tablón ni un archivo de sus edictos; la contratación enlaza a un servicio independiente y se mantiene fuera de alcance. No se añade el BOP de Lleida general como si fuera un tablón municipal.
- **Evidencia conservada:** `evidence/board_initial.html` (respuesta HTML original), una vista previa comprobada en `evidence/preview_904e52b3.html`, y la salida viva `evidence/anuncios.jsonl` / `evidence/anuncios_state.json`.

| Fecha | Título publicado | Expediente | Procedimiento | Categoría | URL de vista previa |
|---|---|---:|---|---|---|
| 2026-12-01 | Anunci d'aprovació inicial del Reglament funcional de la Incubadora d’Empreses | 1035/2026 | Disposicions Normatives | Anuncis | https://bell-lloc.eadministracio.cat/preview-document/904e52b3-40fb-4fcc-9cfd-e84e80988812 |
| 2026-12-01 | Anunci d’aprovació inicial de la modificació de crèdit núm. 8-2026 | 1124/2026 | Modificacions Pressupostàries | Anuncis | https://bell-lloc.eadministracio.cat/preview-document/a2a6cd33-97e5-4eea-a721-56527e0c0be7 |
| 2026-12-01 | Anunci d’aprovació inicial de les bases reguladores de la campanya «Aquest Nadal, comerç local» 2026-2027 | 1103/2026 | Concessió de Subvencions | Anuncis | https://bell-lloc.eadministracio.cat/preview-document/243b8b75-398b-4ad5-8850-cc111e620b1a |
| 2026-11-19 | Reglament Regulador Sistema Sanejament Poligon Vinyes del Mig Bell-lloc durgell | 829/2026 | Disposicions Normatives | Anuncis | https://bell-lloc.eadministracio.cat/preview-document/e2d7a71c-4836-4c2e-8e32-c41dca0baec7 |
| 2026-11-17 | Anunci d'aprovació inicial | 1040/2026 | Modificacions Pressupostàries | Anuncis | https://bell-lloc.eadministracio.cat/preview-document/d315c107-3ded-4e46-98ff-a33108f24d2c |
| 2026-11-17 | Punt 3. Anunci d'aprovació inicial | 829/2026 | Disposicions Normatives | Anuncis | https://bell-lloc.eadministracio.cat/preview-document/5bd3c617-1ccf-4d55-8a1d-762e4aec12eb |
| 2026-11-17 | Punt 4. Anunci d'aprovació inicial | 1001/2026 | Disposicions Normatives | Anuncis | https://bell-lloc.eadministracio.cat/preview-document/596c08bd-c662-4d73-b480-64f287c949d8 |

## Planeamiento / salida de proyectos

- La página oficial municipal [POUM](https://www.bell-lloc.cat/ajuntament/planejament-urbanistic) identifica el Pla d'Ordenació Urbanística Municipal y enlaza la consulta oficial del [RPUC filtrada con el código municipal 25048](http://ptop.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&municipiSel=25048&).
- El registro oficial vigente está en [https://planejamenturbanisme.territori.gencat.cat/rpucportal/#/inici](https://planejamenturbanisme.territori.gencat.cat/rpucportal/#/inici). El enlace antiguo del ayuntamiento redirige a la aplicación actual del RPUC; el HTML de la página municipal acredita el filtro y la existencia del registro, pero no ofrece en sí una lista descargable de expedientes.
- El adaptador mantiene el POUM como registro de proyectos verificado por la página municipal y enlaza al RPUC. No inventa fecha de aprobación/publicación, geometría ni coordenadas. La cobertura de proyectos del adaptador es ese instrumento municipal, no una extracción exhaustiva de modificaciones individuales del RPUC.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_bell_lloc_d_urgell` pasa. Las pruebas validan el POUM sin fechas inferidas y la lectura de dos páginas Wicket simuladas, incluida una convocatoria de personal no urbanística. La captura viva devolvió 7 avisos y estado completo.
