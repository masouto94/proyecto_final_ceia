---
name: notebooks
description: Lectura y edición eficiente de notebooks Jupyter (.ipynb). Usar SIEMPRE que haya que leer, buscar, revisar, depurar, modificar, crear celdas, reordenar o limpiar outputs de un notebook, en lugar de abrir el .ipynb completo. Permite leer solo código, solo markdown, solo outputs o ambos, por celda o rango, y editar una celda sin cargar el resto.
---

# Notebooks

Un `.ipynb` es JSON donde los outputs suelen pesar mucho más que el código. No leerlo entero con `Read` ni `cat`: usar este script, que devuelve solo lo pedido y edita por celda.

```bash
NB="$(git rev-parse --show-toplevel)/.claude/skills/notebooks/scripts/nb.py"
python "$NB" --help
```

## Flujo

1. `index` para ver el mapa (IDs, tipos, tamaños, tipo de salidas).
2. `read` solo de las celdas y la vista que hagan falta.
3. Editar por **ID** (los índices se corren al insertar o borrar).
4. Releer la celda tocada y revisar `git diff --stat`.

## Leer

```bash
python "$NB" index notebooks/04_unidad_de_analisis.ipynb
python "$NB" read <nb>                                  # solo código (default)
python "$NB" read <nb> --ver both --celdas setup,5-8    # código y outputs de esas celdas
```

| `--ver` | Celdas | Fuente | Outputs |
|---|---|---|---|
| `code` (default) | código | sí | no |
| `markdown` | markdown | sí | no |
| `source` | todas | sí | no |
| `outputs` | código con salida | no | sí |
| `both` | código | sí | sí |
| `all` | todas | sí | sí |

| Opción | Para qué |
|---|---|
| `--celdas setup,3,7-9,12-` | IDs, índices (desde 0) o rangos |
| `--grep "regex" [-i]` | solo celdas que matchean en lo que muestra la vista |
| `--errores` | solo celdas con error (combinar con `--ver both`) |
| `--lineas 10:40` | porción de la fuente en celdas largas |
| `--max-output N` | chars por output (default 1500, `0` = completo); recorta el medio |
| `--max-source N` | chars por celda (default sin límite) |
| `--html` | muestra el HTML; por default se usa el texto plano |

Imágenes y otros binarios nunca se imprimen: aparece su tipo y tamaño.

## Editar

El contenido entra por `--archivo`, `--texto` (cosas cortas) o stdin. Para código multilínea usar un heredoc con comillas, que evita problemas de escapado:

```bash
python "$NB" replace <nb> --celda setup --viejo "N = 100" --nuevo "N = 500"

python "$NB" set <nb> --celda reviews-describe <<'EOF'
df = pd.read_parquet(path)
df.describe()
EOF

python "$NB" insert <nb> --id rating-hist --tipo code --despues reviews-describe <<'EOF'
df["rating"].value_counts().sort_index()
EOF

python "$NB" move <nb> --celda rating-hist --antes setup
python "$NB" delete <nb> --celdas rating-hist
python "$NB" clear-outputs <nb> --mayores-que 20000
```

- `replace` para cambios puntuales (exige que el texto sea único salvo `--todas`); `set` para reescribir la celda.
- `set` y `replace` sobre código **borran los outputs** de esa celda porque quedan desactualizados. `--conservar-outputs` solo si el cambio no afecta el resultado (comentarios, formato).
- `insert` exige un ID explícito y descriptivo (convención de `agents/WORKFLOW.md`).
- `delete` y `clear-outputs` no tienen deshacer propio: confirmar que el notebook está commiteado si los outputs costó generarlos.
- Pedir al usuario que guarde y cierre (o recargue) el notebook si lo tiene abierto en Jupyter, porque al guardar desde ahí se pisa la edición.
- El script no ejecuta celdas. Para regenerar outputs: `uv run jupyter nbconvert --to notebook --execute --inplace <nb>` (re-ejecuta todo; en este proyecto puede implicar streaming del dataset, así que preguntar antes).

## Crear un notebook nuevo

Crearlo con `Write` con `"cells": []`, `"nbformat": 4`, `"nbformat_minor": 5` y la metadata del kernel; después agregar celdas con `insert`.

## Cuando crece

- Si `index` muestra outputs pesados: `clear-outputs --mayores-que N`.
- Si una celda supera ~80 líneas o el notebook ~40 celdas: proponer mover la lógica a `src/proyecto_final_ceia/` o partir el notebook, siguiendo `agents/WORKFLOW.md`.
- Las modificaciones de un feature se registran con la skill `control-de-cambios`.
