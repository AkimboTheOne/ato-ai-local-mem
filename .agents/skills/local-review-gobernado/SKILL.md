---
name: local-review-gobernado
description: Realiza una revisión gobernada y de solo lectura de cambios asociados a un PR de este proyecto. Úsala cuando se solicite una revisión gobernada de un PR o se invoque $local-review-gobernado.
---

# Revisión gobernada

Para cada invocación:

1. Lee las instrucciones aplicables de `AGENTS.md` y `ato-ai-skill-governance` en `.codex/skills/ato-ai-skill-governance/SKILL.md`. Aplica sus criterios pertinentes sin repetir sus reglas en esta skill.
2. Identifica el PR asociado a la rama o al cambio solicitado usando el contexto proporcionado o las capacidades GitHub disponibles. Confirma su número o URL, estado y ramas base y de origen antes de analizarlo. Si no se puede identificar un PR, detente e indica que se necesita su URL o número; si la URL o el número proporcionados no son válidos o no permiten encontrar el PR, explica el problema y solicita una URL o un número válidos. No sustituyas el requisito por una revisión local sin PR.
3. Antes de juzgar la implementación, busca en las capacidades y patrones existentes del repositorio si el cambio duplica comportamiento, artefactos o pasos; valora si podía resolverse eliminando o simplificando. Señala redundancia solo si es concreta, introducida por el cambio y accionable; no reportes como defecto una alternativa de diseño meramente posible.
4. Sigue `$review-agent` para analizar el cambio y presentar hallazgos. Por defecto, revisa el diff completo del PR respecto de su rama base. Si la persona solicita revisión parcial, limita el análisis al commit, archivos o alcance indicado dentro del PR identificado y deja claro que no constituye una revisión integral del PR. Inspecciona el contenido completo de los archivos nuevos relevantes, aunque Git no los incluya en un diff normal.
5. Antes del análisis, comunica en una línea el PR, el alcance y el criterio de cierre: una revisión integral cubre todos los cambios del PR; una revisión parcial se limita a los cambios o aspectos que el usuario solicitó específicamente. En ambos casos, informa hallazgos accionables y riesgos o brechas de pruebas relevantes.
6. Agrupa los hallazgos relacionados por causa sin fusionar problemas distintos. Completa esa revisión; no detengas el análisis tras el primer hallazgo.

Esta skill solo revisa. No edites archivos ni apliques correcciones. No encadenes otra revisión integral automáticamente: una nueva revisión requiere petición explícita o un cambio material. Si reaparece un fallo de la misma causa, detén el ciclo y comunica la causa de diseño y los riesgos pendientes según `AGENTS.md`.

Si `$review-agent` no está disponible, indícalo y no simules su ejecución.
