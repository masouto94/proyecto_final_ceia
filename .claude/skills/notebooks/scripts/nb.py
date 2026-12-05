#!/usr/bin/env python
"""Lectura selectiva y edición por celda de notebooks .ipynb.

Solo usa la biblioteca estándar. Al guardar conserva el formato del archivo
(indentación, fin de línea y salto final) para que el diff muestre solo lo editado.
"""

import argparse
import json
import os
import re
import sys
import tempfile
import uuid
from pathlib import Path

ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
VIEWS = {
    # vista: (tipos de celda, muestra fuente, muestra outputs)
    "code": ({"code"}, True, False),
    "markdown": ({"markdown"}, True, False),
    "source": ({"code", "markdown", "raw"}, True, False),
    "outputs": ({"code"}, False, True),
    "both": ({"code"}, True, True),
    "all": ({"code", "markdown", "raw"}, True, True),
}


class NBError(Exception):
    pass


def load(path):
    raw = Path(path).read_bytes()
    text = raw.decode("utf-8")
    nb = json.loads(text)
    if "cells" not in nb:
        raise NBError(f"{path}: no es un notebook nbformat 4")
    indent = re.match(r"\{\r?\n( +)", text)
    style = {
        "newline": "\r\n" if b"\r\n" in raw else "\n",
        "final_newline": text.endswith("\n"),
        "indent": len(indent.group(1)) if indent else 1,
    }
    return nb, style


def dump(nb, style):
    text = json.dumps(nb, ensure_ascii=False, indent=style["indent"])
    if style["final_newline"]:
        text += "\n"
    return text.replace("\n", style["newline"]).encode("utf-8")


def save(path, nb, style):
    path = Path(path)
    handle, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(handle, "wb") as out:
            out.write(dump(nb, style))
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def text_of(value):
    return "".join(value) if isinstance(value, list) else value


def to_lines(text):
    return text.splitlines(keepends=True)


def source_of(cell):
    return text_of(cell.get("source", ""))


def find(cells, ref):
    """Índice de una celda por ID o por posición."""
    for index, cell in enumerate(cells):
        if cell.get("id") == ref:
            return index
    if ref.isdigit() and int(ref) < len(cells):
        return int(ref)
    raise NBError(f"no existe la celda '{ref}' (ver el comando index)")


def select(cells, spec):
    """'3', '2-5', '7-', 'mi-id' y combinaciones separadas por coma."""
    if not spec:
        return list(range(len(cells)))
    chosen = []
    for part in spec.split(","):
        part = part.strip()
        span = re.fullmatch(r"(\d*)-(\d*)", part)
        if span:
            start = int(span.group(1) or 0)
            end = int(span.group(2)) if span.group(2) else len(cells) - 1
            chosen.extend(range(start, min(end, len(cells) - 1) + 1))
        else:
            chosen.append(find(cells, part))
    return sorted(set(chosen))


def output_kinds(cell):
    kinds = []
    for out in cell.get("outputs", []):
        if out["output_type"] == "stream":
            kinds.append(out.get("name", "stream"))
        elif out["output_type"] == "error":
            kinds.append(f"ERROR:{out.get('ename')}")
        else:
            for mime in out.get("data", {}):
                kinds.append(mime.split("/")[-1])
    return list(dict.fromkeys(kinds))


def truncate(text, limit):
    """Recorta por el medio: el principio y el final suelen ser lo informativo."""
    if limit <= 0 or len(text) <= limit:
        return text
    head = limit * 2 // 3
    tail = limit - head
    omitted = len(text) - limit
    return f"{text[:head]}\n[... {omitted} caracteres omitidos ...]\n{text[len(text) - tail:]}"


def render_output(out, html):
    kind = out["output_type"]
    if kind == "stream":
        return f"[{out.get('name')}]\n{ANSI.sub('', text_of(out.get('text', '')))}"
    if kind == "error":
        trace = ANSI.sub("", "\n".join(out.get("traceback", [])))
        return f"[error] {out.get('ename')}: {out.get('evalue')}\n{trace}"
    data = out.get("data", {})
    blocks = []
    if "text/markdown" in data:
        blocks.append(f"[markdown]\n{text_of(data['text/markdown'])}")
    elif "text/plain" in data:
        blocks.append(f"[text]\n{text_of(data['text/plain'])}")
    for mime, value in data.items():
        if mime in ("text/plain", "text/markdown"):
            continue
        size = len(text_of(value) if isinstance(value, (str, list)) else json.dumps(value))
        if mime == "text/html" and (html or "text/plain" not in data):
            blocks.append(f"[html]\n{text_of(value)}")
        else:
            blocks.append(f"[{mime}: {size} caracteres, omitido]")
    return "\n".join(blocks)


def cmd_index(args):
    nb, _ = load(args.notebook)
    cells = nb["cells"]
    size = Path(args.notebook).stat().st_size
    print(f"{args.notebook}: {len(cells)} celdas, {size / 1024:.1f} KB")
    print("idx | id | tipo | líneas | chars fuente | chars output | salidas | primera línea")
    for index, cell in enumerate(cells):
        source = source_of(cell)
        outputs = cell.get("outputs", [])
        weight = len(json.dumps(outputs, ensure_ascii=False)) if outputs else 0
        first = next((line.strip() for line in source.splitlines() if line.strip()), "")
        print(
            f"{index} | {cell.get('id', '-')} | {cell['cell_type']} "
            f"| {len(source.splitlines())} | {len(source)} | {weight} "
            f"| {','.join(output_kinds(cell)) or '-'} | {first[:80]}"
        )


def cmd_read(args):
    nb, _ = load(args.notebook)
    cells = nb["cells"]
    types, show_source, show_outputs = VIEWS[args.ver]
    pattern = re.compile(args.grep, re.I if args.ignorar_mayusculas else 0) if args.grep else None
    lines = None
    if args.lineas:
        span = re.fullmatch(r"(\d*):(\d*)", args.lineas)
        if not span:
            raise NBError("--lineas se escribe como 10:40, 10: o :40")
        lines = (int(span.group(1) or 1), int(span.group(2)) if span.group(2) else None)

    shown = 0
    for index in select(cells, args.celdas):
        cell = cells[index]
        if cell["cell_type"] not in types:
            continue
        source = source_of(cell)
        outputs = cell.get("outputs", [])
        if args.errores and not any(o["output_type"] == "error" for o in outputs):
            continue
        if args.ver == "outputs" and not outputs:
            continue
        rendered = [render_output(o, args.html) for o in outputs] if show_outputs else []
        if pattern:
            haystack = ([source] if show_source else []) + rendered
            if not any(pattern.search(text) for text in haystack):
                continue
        shown += 1
        count = cell.get("execution_count")
        run = f" exec={count}" if count is not None else ""
        print(f"=== [{index}] id={cell.get('id', '-')} {cell['cell_type']}{run} ===")
        if show_source:
            body = source.splitlines()
            if lines:
                body = body[lines[0] - 1 : lines[1]]
            print(truncate("\n".join(body), args.max_source))
        for text in rendered:
            print(f"--- output ---\n{truncate(text.rstrip(), args.max_output)}")
        print()
    if not shown:
        print("Ninguna celda cumple los filtros.")


def new_source(args):
    if args.archivo:
        return Path(args.archivo).read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    if args.texto is not None:
        return args.texto
    if sys.stdin.isatty():
        raise NBError("falta el contenido: --archivo, --texto o stdin")
    return sys.stdin.buffer.read().decode("utf-8-sig").replace("\r\n", "\n")


def apply_source(cell, text, keep_outputs):
    cell["source"] = to_lines(text.rstrip("\n"))
    if cell["cell_type"] == "code" and not keep_outputs:
        cell["outputs"] = []
        cell["execution_count"] = None


def cmd_set(args):
    nb, style = load(args.notebook)
    index = find(nb["cells"], args.celda)
    apply_source(nb["cells"][index], new_source(args), args.conservar_outputs)
    save(args.notebook, nb, style)
    print(f"Celda [{index}] reescrita.")


def read_fragment(literal, file, name):
    if file:
        return Path(file).read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    if literal is None:
        raise NBError(f"falta --{name} o --{name}-archivo")
    return literal


def cmd_replace(args):
    nb, style = load(args.notebook)
    index = find(nb["cells"], args.celda)
    cell = nb["cells"][index]
    old = read_fragment(args.viejo, args.viejo_archivo, "viejo")
    new = read_fragment(args.nuevo, args.nuevo_archivo, "nuevo")
    source = source_of(cell)
    found = source.count(old) if old else 0
    if found == 0:
        raise NBError(f"el texto a reemplazar no está en la celda [{index}]")
    if found > 1 and not args.todas:
        raise NBError(f"aparece {found} veces: dar más contexto o usar --todas")
    apply_source(cell, source.replace(old, new), args.conservar_outputs)
    save(args.notebook, nb, style)
    print(f"Celda [{index}]: {found} reemplazo(s).")


def cmd_insert(args):
    nb, style = load(args.notebook)
    cells = nb["cells"]
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", args.id) or args.id.isdigit():
        raise NBError("ID inválido: 1-64 caracteres A-Z a-z 0-9 - _, no solo números")
    if any(c.get("id") == args.id for c in cells):
        raise NBError(f"el ID '{args.id}' ya existe")
    if args.despues is not None:
        position = find(cells, args.despues) + 1
    elif args.antes is not None:
        position = find(cells, args.antes)
    else:
        position = len(cells)
    cell = {"cell_type": args.tipo}
    if args.tipo == "code":
        cell["execution_count"] = None
    cell["id"] = args.id
    cell["metadata"] = {}
    if args.tipo == "code":
        cell["outputs"] = []
    cell["source"] = to_lines(new_source(args).rstrip("\n"))
    cells.insert(position, cell)
    if (nb.get("nbformat"), nb.get("nbformat_minor", 0)) < (4, 5):
        nb["nbformat_minor"] = 5
        for other in cells:
            other.setdefault("id", uuid.uuid4().hex[:8])
    save(args.notebook, nb, style)
    print(f"Celda '{args.id}' insertada en [{position}].")


def cmd_delete(args):
    nb, style = load(args.notebook)
    chosen = select(nb["cells"], args.celdas)
    if not args.celdas.strip():
        raise NBError("indicar qué celdas borrar")
    names = [f"[{i}] {nb['cells'][i].get('id', '-')}" for i in chosen]
    nb["cells"] = [c for i, c in enumerate(nb["cells"]) if i not in chosen]
    save(args.notebook, nb, style)
    print(f"Borradas: {', '.join(names)}")


def cmd_move(args):
    nb, style = load(args.notebook)
    cells = nb["cells"]
    cell = cells[find(cells, args.celda)]
    reference = args.despues if args.despues is not None else args.antes
    anchor = cells[find(cells, reference)]
    if anchor is cell:
        raise NBError("la celda de referencia es la misma que se mueve")
    cells.remove(cell)
    position = cells.index(anchor) + (1 if args.despues is not None else 0)
    cells.insert(position, cell)
    save(args.notebook, nb, style)
    print(f"Celda movida a [{position}].")


def cmd_clear(args):
    nb, style = load(args.notebook)
    before = Path(args.notebook).stat().st_size
    cleared = 0
    for index in select(nb["cells"], args.celdas):
        cell = nb["cells"][index]
        if cell["cell_type"] != "code" or not cell.get("outputs"):
            continue
        weight = len(json.dumps(cell["outputs"], ensure_ascii=False))
        if weight < args.mayores_que:
            continue
        cell["outputs"] = []
        cell["execution_count"] = None
        cleared += 1
    if cleared:
        save(args.notebook, nb, style)
    after = Path(args.notebook).stat().st_size
    print(f"Outputs borrados en {cleared} celda(s): {before / 1024:.1f} KB -> {after / 1024:.1f} KB")


def add_content_options(parser):
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--archivo", help="archivo con el contenido; si no, se lee stdin")
    group.add_argument("--texto", help="contenido en línea, para cosas cortas")


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Lectura y edición de notebooks")
    sub = parser.add_subparsers(dest="command", required=True)

    def command(name, func, help_text):
        p = sub.add_parser(name, help=help_text)
        p.add_argument("notebook")
        p.set_defaults(func=func)
        return p

    command("index", cmd_index, "mapa de celdas con tamaños")

    p = command("read", cmd_read, "lee celdas filtrando qué mostrar")
    p.add_argument("--ver", choices=VIEWS, default="code")
    p.add_argument("--celdas", help="IDs, índices o rangos: setup,3,7-9")
    p.add_argument("--grep", help="regex sobre lo que muestra la vista")
    p.add_argument("-i", "--ignorar-mayusculas", action="store_true")
    p.add_argument("--errores", action="store_true", help="solo celdas con error")
    p.add_argument("--lineas", help="rango de líneas de la fuente, desde 1: 10:40")
    p.add_argument("--max-source", type=int, default=0, help="chars por celda, 0 = sin límite")
    p.add_argument("--max-output", type=int, default=1500, help="chars por output, 0 = sin límite")
    p.add_argument("--html", action="store_true", help="muestra el HTML aunque haya texto plano")

    p = command("set", cmd_set, "reescribe la fuente de una celda")
    p.add_argument("--celda", required=True)
    add_content_options(p)
    p.add_argument("--conservar-outputs", action="store_true")

    p = command("replace", cmd_replace, "reemplaza un fragmento exacto dentro de una celda")
    p.add_argument("--celda", required=True)
    p.add_argument("--viejo")
    p.add_argument("--viejo-archivo")
    p.add_argument("--nuevo")
    p.add_argument("--nuevo-archivo")
    p.add_argument("--todas", action="store_true")
    p.add_argument("--conservar-outputs", action="store_true")

    p = command("insert", cmd_insert, "agrega una celda (al final si no se indica dónde)")
    p.add_argument("--id", required=True, help="ID descriptivo, por ejemplo reviews-describe")
    p.add_argument("--tipo", choices=("code", "markdown", "raw"), default="code")
    group = p.add_mutually_exclusive_group()
    group.add_argument("--despues")
    group.add_argument("--antes")
    add_content_options(p)

    p = command("delete", cmd_delete, "borra celdas")
    p.add_argument("--celdas", required=True)

    p = command("move", cmd_move, "mueve una celda")
    p.add_argument("--celda", required=True)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--despues")
    group.add_argument("--antes")

    p = command("clear-outputs", cmd_clear, "borra outputs para achicar el archivo")
    p.add_argument("--celdas")
    p.add_argument("--mayores-que", type=int, default=0, help="solo si superan N caracteres")

    args = parser.parse_args()
    try:
        args.func(args)
    except (NBError, OSError, UnicodeDecodeError, json.JSONDecodeError, re.error) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
