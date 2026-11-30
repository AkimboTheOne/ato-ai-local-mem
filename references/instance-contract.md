# Contrato de la instalación

La carpeta que contiene `SKILL.md` es la raíz operativa y debe incluir `wiki/`, `scripts/` y `templates/`. La skill consulta únicamente esa `wiki/`; no acepta una ruta configurada ni una segunda raíz. El manifiesto del instalador registra archivos administrados y no selecciona la memoria. `wiki-model/` es el modelo de instalación; la wiki instalada contiene los datos propios de la instancia.

Si `wiki/` falta, es symlink o tiene un formato incompatible, la consulta se detiene: no busca ni crea otra ubicación. Una instalación anterior con `vault/` requiere [migración manual](legacy-wiki-migration.md); no hay fallback de runtime. `mem/vault/` no es una raíz válida.

## Formato `WIKI_FORMAT` 3

Incluye `AGENTS.md`; `00_inbox/`, `10_areas/`, `20_domains/`, `30_resources/`, `40_archive/`, `50_daily/` y `60_exports/`; además de `_indexes/`, `_maps/` y `_templates/`. La navegación empieza en `_indexes/INDEX.md`, no en un índice raíz.

Cada `20_domains/<id>/` contiene `domain.yml`, `AGENTS.md`, `INDEX.md`, `records/` y `resources/`. `domain.yml` declara `format`, `id`, `title`, `status`, `scope`, `areas` y `routing`; el layout base exige `routing.rules: []`. Un dominio aporta contexto, no permiso de escritura ni clasificación automática.

`VERSION` versiona la skill y `WIKI_FORMAT` el layout; son independientes. Un cambio de formato necesita una migración explícita y reversible antes de actualizar `WIKI_FORMAT`. Los registros conservan metadata, evidencia, enlaces y sucesión. Directorios de RAG que aparezcan en instalaciones históricas no pertenecen al baseline ni autorizan crear índices.
