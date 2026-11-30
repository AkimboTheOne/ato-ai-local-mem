---
name: local-release-publicacion
description: "Publica un release de local-mem después de integrar y validar una versión en main, creando el tag y el release remoto con autorización explícita."
---

# Publicar release de local-mem

Usa esta skill desde el clon fuente, después de que el cambio haya sido integrado en `main`. Sigue [la guía canónica](../../../references/release-readiness.md); esta skill controla su ejecución, no cambia sus criterios.

1. Comprueba el repositorio y confirma que la rama actual sea `main`.
   1a. Verifica que el árbol de trabajo esté limpio.
   1b. Comprueba que la rama esté sincronizada con `origin/main`; detente si hay divergencia.
   1c. Valida `VERSION` y `WIKI_FORMAT`; detente si alguno es inválido.
   1d. Identifica el commit que se publicará y detente si hay dudas sobre el alcance integrado.
2. Calcula el tag esperado `v<VERSION>`. Comprueba que no exista ya en local ni en `origin`. Si existe, nunca lo muevas ni lo sobrescribas: si apunta al commit esperado, continúa solo para comprobar si falta el release; ante cualquier discrepancia, detente.
3. Ejecuta `scripts/release-check.sh --format json` (o `scripts/release-check.ps1 -Format json`). Antes de crear el tag, exige que los checks pasen excepto `tag` y `head_tag`, que pueden estar pendientes según la guía. No interpretes como listo un fallo adicional.
4. Prepara notas verificables desde los cambios entre el tag anterior y el commit candidato. Presenta a la persona la versión, tag, commit, destino remoto, resultados del preflight y notas propuestas. **Antes de crear o publicar el tag y antes de publicar el release en GitHub, obtén autorización humana explícita que cubra esas acciones.** Invocar la skill, completar el preflight o integrar el PR no equivale a esa autorización.
5. Tras la autorización, crea un tag anotado e inmutable en el commit validado, publícalo en `origin` sin force-push y crea el GitHub Release para ese tag con las notas revisadas. Usa la herramienta GitHub disponible o `gh` autenticado; no finjas éxito si falta acceso. No crees otro commit, no mergees PRs y no publiques artefactos adicionales sin autorización.
6. Verifica que el tag remoto apunta al commit previsto, que el GitHub Release existe para ese tag y que el preflight posterior pasa. Si una etapa falla después de publicar el tag, detente y reporta el estado parcial; no borres ni muevas el tag para reintentar.

No automatices la publicación en segundo plano ni encadenes reintentos. Informa los enlaces y resultados observados, incluidos los bloqueos.
