# Documentación de la memoria

## Separación

`doc/memory/` documenta la memoria y conserva el historial del proyecto.
`wiki/` es exclusivamente el layout base de la memoria local: contiene las
carpetas previstas, índices vacíos, plantillas y reglas generales, sin
registros, dominios de ejemplo ni decisiones del proyecto.

Cuando la skill se instala o copia para una instancia, `wiki/` queda junto a
su propio `SKILL.md`. La instancia puede recibir datos solo mediante una
petición explícita y según el contrato de [`local-mem`](../../SKILL.md).
El historial de este repositorio permanece en
[`history/`](history/), fuera de la memoria activa.

El instalador crea cada wiki desde `wiki-model/` y conserva los archivos existentes
en las actualizaciones. Las reglas de exclusión locales no afectan archivos ya
rastreados por Git; la wiki instalada está destinada a versionarse.

## Layout

`WIKI_FORMAT` declara el formato `4`. El baseline incluye `AGENTS.md`, las
carpetas operativas numeradas, `_indexes/`, `_maps/` y `_templates/`. Los
dominios y sus registros se crean únicamente cuando una instancia los
necesita; no se precargan con contexto de `ato-ai-local-mem`.

El catálogo técnico `_indexes/catalog.json` se deriva de los documentos y se
reconstruye con las operaciones de contenido. El contrato y las operaciones están descritos en
[`instance-contract.md`](../../references/instance-contract.md) y
[`wiki-operations.md`](../../references/wiki-operations.md).
