---
name: control-de-cambios
description: Control de cambios del proyecto. Usar SIEMPRE antes de crear o modificar un feature, job, notebook o pipeline, antes de commitear, y cuando se pida saber qué se hizo en una iteración o sprint, quién y cuándo, o deshacer (rollback) un feature o una iteración completa. Registra autor, descripción y fecha de cada cambio.
---

# Control de cambios

Cada feature de una iteración es un **cambio** con tres propiedades:

- **Identificable**: ID único `CC-<AAAAMMDD>-<slug>` y una ficha en `cambios/<ID>.md` con autor, fecha, iteración, HU, título y descripción.
- **Trackeable**: todos sus commits llevan el trailer `Cambio: <ID>`. Los commits y archivos se leen del historial de git, no se anotan a mano.
- **Rollbackeable**: se deshace con un commit nuevo (`Revierte-Cambio: <ID>`), sin reescribir el historial. La ficha se conserva.

Script (solo biblioteca estándar), desde cualquier carpeta del repo:

```bash
CC="$(git rev-parse --show-toplevel)/.claude/skills/control-de-cambios/scripts/cc.py"
python "$CC" --help
```

## Flujo

### 1. Antes de escribir código: abrir el cambio

```bash
python "$CC" nuevo \
  --titulo "Señal de co-compra" \
  --descripcion "Qué se agrega y por qué." \
  --iteracion sprint-4 --hu HU3
```

- **Autor**: sale de `git config user.name` (el usuario dueño del repo). No inventarlo.
- **Fecha**: la del día, la pone el script.
- **Iteración**: `sprint-<n>` según las fechas de la tabla de sprints del `README.md`. Si no es claro a cuál pertenece, preguntar.
- **Un cambio por feature.** Dos features que se podrían querer revertir por separado son dos cambios. Un fix posterior del mismo feature reutiliza su ID.
- Si el feature genera algo que git no versiona (`data/`, runs en el server, tablas, modelos), declararlo con `--fuera-de-git "..."`, incluyendo cómo limpiarlo.

### 2. Commitear

La ficha va en el primer commit del cambio. El trailer se agrega con `--trailer`, que convive bien con otros trailers (`Co-Authored-By`):

```bash
git add cambios/<ID>.md <archivos del feature>
git commit --trailer "Cambio: <ID>" -m "Mensaje en tercera persona o nominal"
```

- Un commit pertenece a **un solo** cambio. No mezclar features.
- Abrir un cambio no autoriza a commitear ni a pushear: eso sigue requiriendo el pedido del usuario. Si no hay pedido, dejar la ficha creada y avisar que falta el commit, porque sin commit no hay rollback.
- **No hacer squash ni rebase que descarte los trailers.** Si un PR se mergea con squash, el mensaje final tiene que conservar `Cambio: <ID>` en el último párrafo, y el PR debe contener un solo cambio.

### 3. Consultar

```bash
python "$CC" listar                        # todos los cambios y su estado
python "$CC" listar --iteracion sprint-4
python "$CC" ver <ID>                      # ficha, commits y archivos
python "$CC" verificar --rango origin/main..HEAD   # commits sin trazabilidad
```

Correr `verificar` al cerrar una iteración y antes de pushear.

### 4. Rollback

Siempre primero la simulación (sin `--ejecutar`), mostrarla al usuario y aplicar solo con su confirmación:

```bash
python "$CC" rollback <ID>                       # simula
python "$CC" rollback <ID> --motivo "..." --ejecutar
python "$CC" rollback --iteracion sprint-4       # toda la iteración
```

- Requiere el árbol sin cambios pendientes. Si hay conflicto, deja el repo como estaba y lo informa; resolverlo a mano con el usuario.
- La simulación avisa si commits posteriores tocan los mismos archivos: revisar si dependen de lo que se va a revertir.
- No deshace nada fuera de git. Informar los "Efectos fuera de git" de la ficha; no borrar `data/` ni nada del server sin pedido explícito.
- Para reaplicar un cambio revertido: `git revert --no-edit <sha del rollback>` y después `git commit --amend --no-edit --trailer "Cambio: <ID>"`.
- Después del rollback, correr lo que valide que el proyecto sigue funcionando (imports, `uv run ceia jobs`, notebook afectado).

## Límites

- Solo hay trazabilidad para lo commiteado con trailer. El historial anterior a esta skill no tiene IDs.
- El estado se calcula sobre la rama actual: un cambio que vive en otra rama figura como "sin commits".
- Los commits de merge no se revierten automáticamente.
