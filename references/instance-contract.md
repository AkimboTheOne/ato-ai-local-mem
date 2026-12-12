# Contrato de la instalación

La carpeta que contiene `SKILL.md` es la raíz operativa y contiene `scripts/` y `templates/`. `.local-mem-install.json` selecciona el alcance de memoria: `skill` o `project`. Los manifiestos anteriores sin `memory_scope` conservan el modo `skill`. En modo `skill`, la wiki es `wiki/` junto a `SKILL.md`. En modo `project`, cada operación recibe una raíz explícita y resuelve exclusivamente `<project-root>/.local-mem/wiki/`; no admite una ruta arbitraria de wiki. `wiki-model/` es el modelo de instalación.

En modo `project`, `<project-root>/.local-mem/project-manifest.json` registra el formato y las huellas del baseline canónico de los archivos del modelo administrados. El contenido restante de la wiki pertenece al proyecto. La actualización se detiene ante cambios locales en archivos del modelo administrados y conserva los archivos no administrados. La migración `skill` → `project` conserva y señala los archivos del modelo distintos del baseline; las actualizaciones posteriores se detienen hasta resolverlos.

Si la wiki esperada falta, es symlink o tiene un formato incompatible, la consulta se detiene: no busca ni crea otra ubicación. En modo `project`, la raíz debe indicarse con `--project-root` y ser un directorio local válido. Una instalación anterior con `vault/` requiere [migración manual](legacy-wiki-migration.md); no hay fallback de runtime. `mem/vault/` no es una raíz válida.

## Formato `WIKI_FORMAT` 4

Incluye `AGENTS.md`; `00_inbox/`, `10_areas/`, `20_domains/`, `30_resources/`, `40_archive/`, `50_daily/` y `60_exports/`; además de `_indexes/`, `_maps/` y `_templates/`. `_indexes/catalog.json` contiene metadata derivada para búsqueda rápida; los `INDEX.md` de dominio siguen siendo navegación humana.

Cada `20_domains/<id>/` contiene `domain.yml`, `AGENTS.md`, `INDEX.md`, `records/` y `resources/`. `domain.yml` declara `format`, `id`, `title`, `status`, `scope`, `areas` y `routing`; el layout base exige `routing.rules: []`. Un dominio aporta contexto, no permiso de escritura ni clasificación automática.

`VERSION` versiona la skill y `WIKI_FORMAT` el layout; son independientes. El actualizador puede preparar explícitamente la migración 3→4: archiva `_indexes/INDEX.md`, genera el catálogo y conserva el archivo original en `40_archive/legacy-index.md`. Otros cambios de formato requieren una migración explícita y reversible. Los registros conservan metadata, evidencia, enlaces y sucesión. Directorios de RAG que aparezcan en instalaciones históricas no pertenecen al baseline ni autorizan crear índices vectoriales.
