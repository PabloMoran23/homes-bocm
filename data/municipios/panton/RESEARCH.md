# Pantón — INE 27041

## Anuncios oficiales

- Taboleiro oficial de anuncios da sede electrónica: https://panton.sedelectronica.gal/board/ — HTTP 200. É unha sede esPublico Gestiona, aínda que o dominio é `sedelectronica.gal`; o lector común funciona directamente con esta URL. A portada municipal https://concellodepanton.es/ enlaza coa sede. A ruta de inicio `https://panton.sedelectronica.gal/info.0` entrou nun bucle de redirección na comprobación directa, pero non bloquea o taboleiro dedicado.
- O taboleiro ofrece o listado «Taboleiro de anuncios» e o botón «Máis». Non se atopou unha ruta separada de arquivo histórico; a paginación do listado accesible é a cobertura capturada. Non se consultou o BOP xeral como fonte municipal, nin se mesturou coa captura o servizo de contratación.

Captura local live do 2026-12-06 mediante `municipio.anuncios_runner.update`, con `_output_dir` apuntando a `evidence/`: 3 páxinas do listado (páxina inicial máis 2 chamadas Ajax), 2 clics, 21 avisos únicos, `truncated=false` e `complete=true`. Categorías orixinais: Anuncios 15, Emprego Público 4, Bandos 2. Datas de publicación documentadas: 2024-12-30 a 2026-12-02; 21/21 teñen data, título, expediente, procedemento, categoría e descrición. Cada fila trae un URL público HTTPS `/preview-document/<UUID>` usado como ligazón ao documento. O listado non ofreceu un campo separado de anexos. Hai avisos doutras administracións tamén publicados neste taboleiro; recóllense porque forman parte do taboleiro oficial, sen filtrar por emisor ou materia.

Evidencia local resultante: `evidence/anuncios.jsonl` e `evidence/anuncios_state.json`. Todos os avisos quedan `pendiente` para clasificación posterior e conservan `categoria` e `procedimiento` do taboleiro.

## Planeamento

- A busca ambiental oficial da Xunta expón o expediente 2821/2026, 2026AAE3065: https://medioambiente.xunta.gal/busca-por-palabra-clave?_aaeKeyword_WAR_aae__spage=%2Fportlet_action%2Faae%2FdetalleProxecto%3Fid%3D2821&_aaeKeyword_WAR_aae_id=2821&p_p_col_count=1&p_p_col_id=column-2&p_p_id=aaeKeyword_WAR_aae&p_p_lifecycle=0&p_p_mode=view&p_p_state=normal. Titúlase «Plan básico municipal do concello de Pantón», tipoloxía «Outro planeamento urbanístico» e consta como «AAE rematada». A Xunta indica que Pantón carece de planeamento xeral e que o PBM segue a súa tramitación: https://medioambiente.xunta.gal/novas_ma?content=nova_024425.html.
- A ficha documenta consulta pública 2026-01-20–2026-03-03, informe ambiental 2026-04-27 e publicación DOG 2026-05-13. Publica o documento de consultas, borrador, documento ambiental estratéxico, IAE e publicación DOG; as ligazóns quedan en `url_documentos` no rexistro de proxecto.
- Maniféstase un rexistro de proxecto de planeamento en `proyectos.jsonl`; as datas de aprobación definitiva e a xeometría non están acreditadas, por iso quedan sen afirmar e `publication_ready=false`. O expediente histórico de PXOM 2070/2018 non se toma como plan aprobado: a Xunta confirma que o concello continúa sen planeamento xeral.

## Cobertura restante

`licencias.enabled=false`: non se verificou rexistro público de licenzas concedidas. `schedule.enabled=false`. O taboleiro limita a lectura ao listado público paginado que ofrece a sede; non hai arquivo distinto visible. O feed ambiental é unha fonte de planeamento, non unha fonte de todos os anuncios; estes seguen a vir do taboleiro municipal.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_panton`: 2 tests passed. Cobren un aviso non urbanístico e a navegación paginada do lector.
- A captura live real xerou 21 avisos, 0 truncamentos e datas/documentos comprobables. O rexistro urbanístico é un único PBM en tramitación e non inclúe coordenadas inventadas.
