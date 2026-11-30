---
name: local-review-gobernado
description: Realiza una revisión integral, gobernada y de solo lectura de los cambios de este proyecto. Úsala cuando se solicite una revisión gobernada o se invoque $local-review-gobernado.
---

# Revisión gobernada

Para cada invocación:

1. Lee las instrucciones aplicables de `AGENTS.md` y `ato-ai-skill-governance` en `.codex/skills/ato-ai-skill-governance/SKILL.md`. Aplica sus criterios pertinentes sin repetir sus reglas en esta skill.
2. Antes de juzgar la implementación, busca en las capacidades y patrones existentes del repositorio si el cambio duplica comportamiento, artefactos o pasos; valora si podía resolverse eliminando o simplificando. Señala redundancia solo si es concreta, introducida por el cambio y accionable; no reportes como defecto una alternativa de diseño meramente posible.
3. Sigue `$review-agent` para analizar el cambio y presentar hallazgos. Por defecto, revisa todos los cambios del repositorio frente a `HEAD`: preparados, no preparados y archivos nuevos. Inspecciona el contenido completo de los archivos nuevos, aunque Git no los incluya en un diff normal. Respeta un objetivo distinto si la persona especifica un commit, rama base o alcance.
4. Antes del análisis, comunica en una línea el alcance y el criterio de cierre: una revisión integral que cubra todos los aspectos relevantes del cambio propuesto, con hallazgos accionables y riesgos o brechas de pruebas relevantes.
5. Agrupa los hallazgos relacionados por causa sin fusionar problemas distintos. Completa esa revisión; no detengas el análisis tras el primer hallazgo.

Esta skill solo revisa. No edites archivos ni apliques correcciones. No encadenes otra revisión integral automáticamente: una nueva revisión requiere petición explícita o un cambio material. Si reaparece un fallo de la misma causa, detén el ciclo y comunica la causa de diseño y los riesgos pendientes según `AGENTS.md`.

Si `$review-agent` no está disponible, indícalo y no simules su ejecución.
