---
name: local-mem
description: Recupera contexto documentado cuando una tarea dependa de decisiones, convenciones, restricciones o lecciones previas. Usa la wiki aislada de esta skill o la wiki compartida del proyecto según el alcance registrado; no busca otras memorias.
---

# Módulo Local de Memoria

## Activación y ámbito

Activa esta skill cuando la tarea dependa de contexto previo del proyecto que
deba recuperarse de la memoria local, como decisiones, convenciones,
restricciones acordadas o lecciones aprendidas. Si no necesitas ese contexto
para resolverla, no cargues la wiki. El manifiesto de instalación define el
alcance. En modo `skill`, la memoria es `wiki/` junto a este archivo; en modo
`project`, usa únicamente `<project-root>/.local-mem/wiki/`, indicada de forma
explícita al invocar las interfaces. Las instalaciones anteriores sin alcance
registrado se interpretan como `skill`. No busques ni deduzcas otras raíces.

La memoria contiene conocimiento explícito y trazable; no guarda conversaciones
ni infiere datos para persistirlos. Usa español en la comunicación y conserva
en inglés las rutas, comandos e identificadores de contrato.
Por tanto, no busques ni mezcles memoria de otros proyectos, plugins o agentes.
Tampoco uses memorias de otras instalaciones.

## Flujo

Al necesitar memoria, determina el alcance del manifiesto y ejecuta una vez
`scripts/wiki.sh check` o `scripts/wiki.ps1 check` —añade `--project-root`
(`-ProjectRoot` en PowerShell) en modo `project`— y comunica el estado. Si la
wiki falta, es ambigua,
incompatible o contiene una ruta enlazada, explica el fallo y que no puedes
consultar esa memoria; sugiere revisar/restaurar la instalación o, si aún usa
`vault/`, seguir la [migración manual](references/legacy-wiki-migration.md).
Detén la consulta: no inicialices ni cambies el formato de la wiki, ni busques
otra ubicación. En modo `project`, si no conoces la raíz explícita del proyecto,
solicítala; no la infieras desde el directorio de trabajo. La recomendación no
autoriza una escritura. Con una estructura
válida, consulta `_indexes/catalog.json` y lee solo mapas, metadata y registros
pertinentes;
nunca cargues todos los registros por defecto.

Elige el flujo por la intención de la petición, no por palabras clave. Cuando
necesites una CLI de esta skill, consulta [capabilities.json](references/capabilities.json)
para descubrir sus comandos, argumentos, efectos y referencia contractual. Para
migrar una instalación que aún usa `vault/`, consulta directamente
[legacy-wiki-migration.md](references/legacy-wiki-migration.md). Si importa el
formato o la raíz operativa, consulta [instance-contract.md](references/instance-contract.md).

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
