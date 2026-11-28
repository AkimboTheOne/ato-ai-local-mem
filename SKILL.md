---
name: local-mem
description: Recupera contexto documentado del proyecto desde la memoria Markdown de esta instalación cuando una tarea dependa de decisiones, convenciones, restricciones o lecciones previas. Limita la consulta a `wiki/` junto a este `SKILL.md`; no busca ni mezcla memoria de otras instalaciones, proyectos, plugins o agentes.
---

# Módulo Local de Memoria

## Activación y ámbito

Activa esta skill cuando la tarea dependa de contexto previo del proyecto que
deba recuperarse de la memoria local, como decisiones, convenciones,
restricciones acordadas o lecciones aprendidas. Si no necesitas ese contexto
para resolverla, no cargues la wiki. La única memoria de esta instancia es
`wiki/` junto a este archivo. No deduzcas otra ubicación desde el proyecto, el
directorio de trabajo u otra skill.

La memoria contiene conocimiento explícito y trazable; no guarda conversaciones
ni infiere datos para persistirlos. Usa español en la comunicación y conserva
en inglés las rutas, comandos e identificadores de contrato.
Por tanto, no busques ni mezcles memoria de otros proyectos, plugins o agentes.
Tampoco uses memorias de otras instalaciones.

## Flujo

Al necesitar memoria, ejecuta una vez `scripts/wiki.sh check` o
`scripts/wiki.ps1 check` y comunica el estado. Si `wiki/` falta, es ambigua,
incompatible o contiene una ruta enlazada, explica el fallo y que no puedes
consultar esa memoria; sugiere revisar/restaurar la instalación o, si aún usa
`vault/`, seguir la [migración manual](references/legacy-wiki-migration.md).
Detén la consulta: no inicialices ni cambies el formato de la wiki, ni busques
otra ubicación. La recomendación no autoriza una escritura. Con una estructura
válida, lee solo reglas, índices, mapas, metadata y registros pertinentes;
nunca cargues todos los registros por defecto.

Elige el flujo por la intención de la petición, no por palabras clave:

| Intención | Interfaz y lectura |
| --- | --- |
| Recuperar contexto previo | Tras `check`, lee selectivamente `wiki/`; consulta [instance-contract.md](references/instance-contract.md) si importa el formato o la raíz. |
| Encontrar evidencia local | `scripts/search.py`; consulta [search.md](references/search.md). |
| Leer, proponer, crear o actualizar contenido; planear movimiento, retiro o conversión de Wikilinks | `scripts/content.py`; consulta [content-operations.md](references/content-operations.md). |
| Diagnosticar o cambiar layout, dominios o registros raíz heredados | `scripts/wiki.sh` o `scripts/wiki.ps1`; consulta [wiki-operations.md](references/wiki-operations.md). |
| Migrar una instalación que aún usa `vault/` | Consulta [legacy-wiki-migration.md](references/legacy-wiki-migration.md). |
| Preparar un release de la skill | Consulta [release-readiness.md](references/release-readiness.md). |

## Autoridad y límites

Leer, buscar, `check` y los planes `content.py` son de solo lectura.
`wiki.sh migration-plan` sí escribe propuestas. Toda escritura requiere una
petición humana explícita. No clasifiques dominios ni apliques routing
automáticamente. Los movimientos y retiros requieren revisar referencias y
aplicar el plan manualmente bajo el lock. Tras una mutación, revisa los
archivos afectados y ejecuta `check`; ante ambigüedad, conflicto o error,
detente y conserva la evidencia.

`VERSION` y `WIKI_FORMAT` versionan, respectivamente, la skill y el layout.
Esta skill no implementa RAG, embeddings, sincronización, fusión de wikis,
ejecución en segundo plano ni aprendizaje adaptativo.
