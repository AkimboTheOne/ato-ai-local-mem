---
name: local-pr-preparacion
description: "Prepara cambios de este proyecto para revisión en GitHub: comprueba rama y SemVer, publica commits y crea o completa el PR asociado."
---

# Preparar PR

1. Confirma que el repositorio y la rama activa corresponden al cambio de esta conversación. La rama debe seguir `codex/<scope>` y reflejar el alcance. Si no encaja, detente y reporta el problema; no cambies de rama automáticamente.
2. Revisa `git status`, cambios preparados, no preparados y commits locales pendientes de push. Incluye solo cambios atribuibles al objetivo. Si detectas trabajo ajeno, mezclado o dudoso, detente antes de cambiar archivos, crear commits o publicar.
3. Clasifica el diff completo frente al último tag de release y sigue `references/release-readiness.md` para validar la `VERSION` de la raíz. Actualízala en el cambio si hace falta; no cambies `WIKI_FORMAT` salvo que cambie el contrato de datos. No crees tags.
4. Cuando la persona solicite explícitamente preparar y publicar el PR, confirma el alcance, crea commits de los cambios correspondientes y haz `git push` a la rama actual, sin force-push. Usa las herramientas GitHub para buscar PRs abiertos por repositorio y rama de origen. Actualiza el título y cuerpo del único PR coincidente; si no existe, crea uno dirigido a la rama predeterminada. Si hay varios candidatos o el destino no está claro, detente y consulta.
5. Deja el PR listo para revisión, completando título y descripción con el propósito del cambio y las verificaciones realmente realizadas. Crea PRs nuevos con `draft: false`; si el PR existente está en borrador, márcalo listo con `github_mark_pull_request_ready_for_review`. No lo mergees. Si una acción no puede completarse, informa el estado alcanzado y el bloqueo.

No incluyas en el paquete portable `local-mem` esta skill local. Si las herramientas de GitHub no están disponibles, no simules la operación del PR.
