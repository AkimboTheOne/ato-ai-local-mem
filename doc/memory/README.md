# Documentación de la memoria

## Separación

`doc/memory/` documenta la memoria y conserva el historial del proyecto.
`wiki/` es exclusivamente el layout base de la memoria local: contiene las
carpetas previstas, índices vacíos, plantillas y reglas generales, sin
registros, dominios de ejemplo ni decisiones del proyecto.

En alcance `skill`, `wiki/` queda junto al `SKILL.md` instalado. En alcance
`project`, la wiki compartida queda en `<proyecto>/.local-mem/wiki/` y solo se
resuelve mediante la raíz explícita del proyecto en las interfaces de
[`local-mem`](../../SKILL.md). En ambos alcances, las escrituras requieren una
petición explícita.
El historial de este repositorio permanece en
[`history/`](history/), fuera de la memoria activa.

El instalador crea cada wiki desde `wiki-model/` y conserva los archivos
existentes en las actualizaciones. En alcance `project`,
`.local-mem/project-manifest.json` registra los archivos del modelo. Las reglas
de exclusión locales no afectan archivos ya rastreados por Git; la wiki está
destinada a versionarse.

## Layout

`WIKI_FORMAT` declara el formato `4`. El baseline incluye `AGENTS.md`, las
carpetas operativas numeradas, `_indexes/`, `_maps/` y `_templates/`. Los
dominios y sus registros se crean únicamente cuando una instancia los
necesita; no se precargan con contexto de `ato-ai-local-mem`.

El catálogo técnico `_indexes/catalog.json` se deriva de los documentos y se
reconstruye con las operaciones de contenido. El contrato y las operaciones están descritos en
[`instance-contract.md`](../../references/instance-contract.md) y
[`wiki-operations.md`](../../references/wiki-operations.md).
