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
2. Calcula el tag esperado `v<VERSION>` y comprueba si existe localmente, en `origin` o como GitHub Release. Si un tag existe, verifica que apunte al commit validado; nunca lo muevas ni lo sobrescribas. Si existe en remoto pero falta localmente, obtén ese tag y valida su commit antes de continuar. Si ya existe el GitHub Release, informa y termina sin modificarlo.
3. Ejecuta `scripts/release-check.sh --format json` (o `scripts/release-check.ps1 -Format json`). Exige que pasen todos los checks; solo `tag` y `head_tag` pueden estar pendientes cuando todavía no existe el tag, según la guía. No interpretes como listo ningún otro fallo.
4. Prepara notas verificables desde los cambios entre el tag anterior y el commit candidato. Presenta a la persona la versión, tag, commit, destino remoto, resultados del preflight, estado del tag y del release, y las notas propuestas. **Antes de cada acción remota pendiente —publicar el tag o crear el GitHub Release— obtén autorización humana explícita para esa acción.** Invocar la skill, completar el preflight o integrar el PR no equivale a esa autorización.
5. Tras la autorización, crea un tag anotado solo si no existe ni localmente ni en remoto; si ya existe localmente y fue validado, publícalo solo cuando falte en `origin`. Crea el GitHub Release solo cuando todavía no exista, usando el tag verificado y las notas aprobadas. Usa la herramienta GitHub disponible o `gh` autenticado; no finjas éxito si falta acceso. No crees otro commit, no mergees PRs y no publiques artefactos adicionales sin autorización.
6. Verifica que el tag remoto apunta al commit previsto, que el GitHub Release existe para ese tag y que el preflight posterior pasa. Si una etapa falla después de publicar el tag, detente y reporta el estado parcial; no borres ni muevas el tag para reintentar.

No automatices la publicación en segundo plano ni encadenes reintentos. Informa los enlaces y resultados observados, incluidos los bloqueos.
