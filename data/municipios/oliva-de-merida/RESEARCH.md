# Oliva de Mérida: fuentes y captura

Verificación y captura pública de solo lectura ejecutadas el **2026-12-06**.

## Anuncios municipales

- Tablón oficial Gestiona: <https://olivademerida.sedelectronica.es/board/>.
- Se recorrió una página del tablón; el lector no encontró botón «Mostrar más» (0 clics AJAX). Se capturaron **2 avisos** y el estado del lector fue `complete: true`, `truncated: false`.
- El tablón expuso `Bando matanzas domiciliarias` (publicación `2026-10-28`, expediente `365/2026`, procedimiento `Procedimiento Genérico`, categoría `Bandos`) y `DECRETO 2026-0165 [convocatoria]` (publicación `2026-10-27`, expediente `254/2026`, procedimiento `Servicios Sociales`, categoría `Anuncios`). Ambos incluyen URL oficial de previsualización documental. Se conservaron ambos sin filtro temático y quedaron con `clase: pendiente`.
- La página del tablón no ofrece un archivo histórico ni un enlace de paginación. La portada de la sede enlaza al mismo tablón. La ruta raíz de la sede puede devolver una redirección circular, pero la URL directa del tablón fue accesible y la lectura terminó sin errores.
- La sede muestra también el [perfil del contratante](https://olivademerida.sedelectronica.es/contractor-profile-list), que es un servicio de contratación separado, no otro tablón municipal. El [BOP de Badajoz](https://www.dip-badajoz.es/eli) es el boletín provincial general; se deja como enlace útil y no se incorpora como si fuese un tablón municipal ni se declara incompleto el tablón por omitir ese flujo general.

## Planeamiento / proyectos

- Fuente oficial verificada: [Registro de Instrumentos de Planeamiento de SITEX](https://sitex.juntaex.es/SITEX/ptofiguras/ripu), Junta de Extremadura. SITEX enlaza cada registro a su ficha pública `viewsigcat`.
- Se consultó **1 página de registro** y **8 fichas de instrumento** de Oliva de Mérida; la página de registro incluye los resultados completos en el HTML y no expone paginación. Se generaron **8 registros de proyecto**. Todas las fichas muestran estado `Vigente`, referencia de registro, título, trámites fechados y documentos de publicación cuando existen.
- Metadatos: 8 fechas de depósito; 8 fechas de aprobación definitiva; 8 fechas de publicación definitiva; **67 trámites** y **27 enlaces documentales** asociados a los trámites. Fechas de depósito: `2008-07-18` a `2019-12-12`; fechas de aprobación: `2008-02-28` a `2019-09-26`; fechas de publicación definitiva: `2008-08-11` a `2020-02-05`. Las fechas se normalizaron desde las fechas explícitas de SITEX. SITEX no proporciona geometría comprobada en estas fichas; no se inventó.
- La ficha de cada proyecto conserva su URL SITEX y los documentos BOP/DOE enlazados por la propia ficha. Las publicaciones del BOP son adjuntos del expediente SITEX y no se usó el BOP provincial como un feed municipal independiente.

## Captura reproducible

- `municipio.anuncios_runner.update` se ejecutó con `manifest._output_dir` apuntando a `evidence/`. Resultados: **2 anuncios**, 0 clics, `complete: true`, `truncated: false`.
- El lector guardó evidencia en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; los 8 proyectos se guardaron en `evidence/proyectos.jsonl` mediante el adaptador.
- Tests deterministas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_oliva_de_merida` (2 tests, OK). Incluyen una publicación no urbanística y la lectura de tres páginas de tablón con paginación.
