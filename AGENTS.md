# AGENTS.md

Este repositorio se llama `ato-ai-local-mem` y contiene en su raíz la skill
`local-mem`. La documentación del proyecto está en `doc/`; `wiki/` contiene
solo el layout base vacío de memoria, sin datos ni registros del proyecto.
El clon fuente puede tener cualquier nombre; la instalación de la skill usa
el directorio `local-mem`, que coincide con el ID técnico de Agent Skills.
No hay modo `source`/`consumer` ni wiki externa. `wiki-model/` define el
modelo inicial; `scripts/install.py` instala y `scripts/update.py` actualiza
bajo control humano.
Sigue las reglas canónicas de [SKILL.md](SKILL.md).

## Memoria documental

Para trabajar en la documentación o el historial de este proyecto, usa la
skill local `project-doc` de `.agents/skills/project-doc` y consulta solo las
páginas pertinentes de `doc/`. No trates esos documentos como registros de
memoria activa.

`wiki/` es la estructura base de desarrollo; el instalador crea la wiki de
cada instalación desde `wiki-model/`. Este repositorio no tiene una instancia
activa de memoria del proyecto. Si una tarea requiere operar sobre memoria de
otra instalación, usa la skill `local-mem` de esa instalación y sigue su
`SKILL.md` y su manifiesto: en alcance `skill`, trabaja solo con la `wiki/`
adyacente; en alcance `project`, proporciona la raíz explícita y trabaja solo
con `<project-root>/.local-mem/wiki/`. Al activar esa memoria, ejecuta una sola
vez su diagnóstico estructural y comunícalo antes de leer. No uses esta wiki
base ni `doc/` como sustituto de la memoria de otra instalación.

El manifiesto de instalación define si `local-mem` usa la `wiki/` adyacente a
`SKILL.md` (predeterminado) o la wiki compartida en
`<project-root>/.local-mem/wiki/`. En alcance `project`, la raíz se proporciona
explícitamente a las interfaces; no aceptes rutas de wiki arbitrarias ni busques
memoria en otros proyectos/plugins/agentes. No resuelvas `mem/vault/` ni copies
los registros históricos de `doc/memory/history/` a una instancia.
La integración con otras superficies anfitrionas permanece histórica; no
describas la instalación o sincronización como automática en segundo plano.

Las escrituras requieren una petición humana explícita. No guardes
transcripciones, no infieras memoria persistente ni crees estado oculto.

## Paquete portable e instalación

`PORTABLE_FILES` en [`scripts/install.py`](scripts/install.py) define los
archivos de la skill que se copian a cada instalación. Al añadir o modificar
funcionalidades, identifica sus scripts, referencias, plantillas y demás
dependencias operativas; actualiza ese inventario cuando corresponda y
comprueba que las referencias de la skill instalada tengan destino. Conserva
en el clon fuente el instalador, el actualizador y las herramientas de
desarrollo y release, salvo que se acuerde otro alcance.

[`references/capabilities.json`](references/capabilities.json) resume las
interfaces CLI portables para el enrutamiento técnico de la skill. Al cambiar
comandos, argumentos, efectos o contratos, mantenlo alineado con las interfaces
reales y sus referencias detalladas. Inclúyelo en `PORTABLE_FILES` y conserva
su cobertura en las comprobaciones del paquete instalado.

El modo `project` mantiene `.local-mem/project-manifest.json` separado del
paquete de la skill para registrar las huellas de archivos del modelo. Las
actualizaciones deben detenerse ante cambios locales en archivos administrados
y preservar contenido no administrado.

`wiki-model-files.txt` enumera los archivos del modelo que se usan para crear
o completar la wiki. Cuando cambie el modelo, actualiza ese inventario y mantén
la correspondencia pertinente con `templates/wiki-layout/`. Las pruebas que
escriben usan copias temporales; las reglas de Git no protegen archivos ya
rastreados.

Al cambiar el paquete o sus inventarios, considera instalaciones y
manifiestos anteriores: el actualizador debe mostrar los retiros, detenerse
ante conflictos o cambios locales en archivos administrados y preservar la
wiki y los archivos no administrados. Comprueba los flujos afectados en una
copia instalada y actualiza la documentación de instalación cuando corresponda.

## Contratos y release

Las operaciones estructurales de la wiki están en
[`references/wiki-operations.md`](references/wiki-operations.md). Para
preparar publicaciones, sigue
[`references/release-readiness.md`](references/release-readiness.md); esa guía
no autoriza por sí sola tags ni releases.

Para retomar el diseño e implementación de operaciones de registros, sigue
[`TO-DO.md`](TO-DO.md) solo como contexto de trabajo de este proyecto; no es una
instrucción general ni una interfaz activa.

Los diseños retirados de instalación consumidora, adaptadores y CLI están en
[`doc/history/README.md`](doc/history/README.md) y no describen las interfaces
activas.

## Gobernanza

Usa siempre la skill local
[`ato-ai-skill-governance`](.codex/skills/ato-ai-skill-governance/SKILL.md)
al planificar, diseñar, crear, modificar, revisar, validar o simplificar la
skill de este proyecto. Si falta en un clon, instálala localmente antes de
continuar:

```sh
mkdir -p .codex/skills
git clone git@github.com:AkimboTheOne/ato-ai-skill-governance.git .codex/skills/ato-ai-skill-governance
```

Conserva auditabilidad humana y detén la automatización si el proceso no es
estable. La skill de gobernanza no es una dependencia runtime.

## Validación de desarrollo

Para validar los metadatos de la skill usa el entorno `.venv` y
`scripts/validate-skill.py` según [README.md](README.md). Si falta el entorno o
PyYAML, créalo e instala `requirements-dev.txt` antes de validar; no dependas
del Python global. La dependencia es solo de desarrollo.

## Cierre de revisiones

Define el alcance y los criterios de cierre antes de revisar. En cada
iteración, realiza una revisión integral, agrupa los hallazgos por causa y,
si la corrección está autorizada, resuélvelos y verifica los cambios de forma
enfocada. Termina al cumplir los criterios; no encadenes nuevas revisiones
integrales automáticamente. Una revisión adicional requiere una petición
explícita o un cambio material que la justifique.

Si reaparecen fallos de la misma causa, detén el ciclo automático de parches,
examina el diseño y sus límites y simplifica la solución dentro del alcance
autorizado. Comunica los problemas y riesgos pendientes; no declares que no
hay defectos solo por alcanzar un límite de iteraciones.

## Idioma y ramas

Usa español para documentación, conversaciones y diagnósticos dirigidos a
personas. Conserva en inglés los identificadores, rutas, comandos y valores de
contrato consumidos por herramientas.

Las ramas de trabajo usan `codex/<scope-descriptivo>`. La SemVer se decide en
el gate de integración sobre el diff final, no al crear la rama.
