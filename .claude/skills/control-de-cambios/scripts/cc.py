#!/usr/bin/env python
"""Control de cambios sobre git: cada feature tiene una ficha y sus commits un trailer.

    Cambio: CC-...           el commit forma parte del cambio
    Revierte-Cambio: CC-...  el commit deshace el cambio

El estado y la lista de archivos se derivan del historial, no se escriben a mano.
Solo usa la biblioteca estándar.
"""

import argparse
import datetime as dt
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

RECORDS_DIR = "cambios"
TRAILER = "Cambio"
REVERT_TRAILER = "Revierte-Cambio"
FIELDS = ("id", "autor", "fecha", "iteracion", "hu", "titulo")


class CCError(Exception):
    pass


def git(*args, input_bytes=None, check=True):
    proc = subprocess.run(["git", *args], input=input_bytes, capture_output=True)
    if check and proc.returncode != 0:
        raise CCError(f"git {' '.join(args)}\n{proc.stderr.decode('utf-8', 'replace').strip()}")
    return proc


def git_out(*args):
    return git(*args).stdout.decode("utf-8", "replace").strip()


def repo_root():
    return Path(git_out("rev-parse", "--show-toplevel"))


def slugify(text):
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")
    return slug[:40].rstrip("-")


def one_line(text):
    return " ".join(text.split())


def read_record(path):
    text = path.read_text(encoding="utf-8-sig")
    match = re.match(r"---\r?\n(.*?)\r?\n---\r?\n?(.*)", text, re.S)
    if not match:
        raise CCError(f"{path}: la ficha no tiene encabezado '---'")
    record = {}
    for line in match.group(1).splitlines():
        key, _, value = line.partition(":")
        record[key.strip()] = value.strip()
    record["cuerpo"] = match.group(2).strip()
    record["path"] = path
    return record


def load_records():
    directory = repo_root() / RECORDS_DIR
    records = [read_record(p) for p in sorted(directory.glob("CC-*.md"))]
    return {r["id"]: r for r in records}


def history():
    """Commits alcanzables desde HEAD, del más nuevo al más viejo."""
    if git("rev-parse", "--verify", "-q", "HEAD", check=False).returncode != 0:
        return []
    fmt = (
        "%H%x1f%h%x1f%P%x1f%ad%x1f%s%x1f"
        f"%(trailers:key={TRAILER},valueonly,separator=%x2C)%x1f"
        f"%(trailers:key={REVERT_TRAILER},valueonly,separator=%x2C)%x1e"
    )
    commits = []
    # Sin git_out: strip() considera espacios a \x1e y \x1f y se come campos vacíos.
    log = git("log", "--topo-order", "--date=short", f"--format={fmt}").stdout.decode("utf-8", "replace")
    for chunk in log.split("\x1e"):
        if not chunk.strip():
            continue
        sha, short, parents, date, subject, changes, reverts = chunk.lstrip("\n").split("\x1f")
        commits.append(
            {
                "sha": sha,
                "short": short,
                "parents": parents.split(),
                "date": date,
                "subject": subject,
                "changes": [v.strip() for v in changes.split(",") if v.strip()],
                "reverts": [v.strip() for v in reverts.split(",") if v.strip()],
            }
        )
    return commits


def active_commits(change_id, commits):
    """Commits del cambio posteriores a su último rollback (del más nuevo al más viejo)."""
    active = []
    for commit in commits:
        if change_id in commit["reverts"]:
            break
        if change_id in commit["changes"]:
            active.append(commit)
    return active


def state(change_id, commits):
    if active_commits(change_id, commits):
        return "aplicado"
    if any(change_id in c["reverts"] for c in commits):
        return "revertido"
    return "sin commits"


def files_of(sha):
    out = git_out("diff-tree", "--root", "--no-commit-id", "--name-status", "-r", sha)
    return [line.split("\t", 1) for line in out.splitlines() if line]


def cmd_nuevo(args):
    root = repo_root()
    today = dt.date.today()
    author = args.autor or git_out("config", "user.name")
    if not author:
        raise CCError("git config user.name está vacío: pasar --autor")
    slug = slugify(args.titulo)
    if not slug:
        raise CCError("el título no tiene caracteres utilizables para el ID")
    change_id = f"CC-{today:%Y%m%d}-{slug}"
    path = root / RECORDS_DIR / f"{change_id}.md"
    if path.exists():
        raise CCError(f"ya existe {path}: usar un título distinto")
    values = {
        "id": change_id,
        "autor": one_line(author),
        "fecha": today.isoformat(),
        "iteracion": one_line(args.iteracion),
        "hu": one_line(args.hu or "-"),
        "titulo": one_line(args.titulo),
    }
    header = "\n".join(f"{key}: {values[key]}" for key in FIELDS)
    body = f"## Descripción\n\n{args.descripcion.strip()}\n"
    if args.fuera_de_git:
        body += f"\n## Efectos fuera de git\n\n{args.fuera_de_git.strip()}\n"
    path.parent.mkdir(exist_ok=True)
    path.write_text(f"---\n{header}\n---\n\n{body}", encoding="utf-8", newline="\n")
    print(f"ID:    {change_id}")
    print(f"Ficha: {path.relative_to(root).as_posix()}")
    print(f'Commit: git commit --trailer "{TRAILER}: {change_id}" -m "<mensaje>"')


def cmd_listar(args):
    records = load_records()
    commits = history()
    rows = [
        r for r in records.values() if not args.iteracion or r.get("iteracion") == args.iteracion
    ]
    if not rows:
        print("No hay cambios registrados.")
        return
    print("| ID | Fecha | Autor | Iteración | HU | Estado | Commits | Título |")
    print("|---|---|---|---|---|---|---:|---|")
    for r in sorted(rows, key=lambda r: (r.get("fecha", ""), r["id"])):
        print(
            f"| {r['id']} | {r.get('fecha')} | {r.get('autor')} | {r.get('iteracion')} "
            f"| {r.get('hu')} | {state(r['id'], commits)} "
            f"| {len(active_commits(r['id'], commits))} | {r.get('titulo')} |"
        )


def cmd_ver(args):
    records = load_records()
    commits = history()
    record = records.get(args.id)
    related = [c for c in commits if args.id in c["changes"] or args.id in c["reverts"]]
    if not record and not related:
        raise CCError(f"no existe el cambio {args.id}")
    if record:
        for key in FIELDS:
            print(f"{key}: {record.get(key)}")
        print(f"estado: {state(args.id, commits)}\n\n{record['cuerpo']}")
    else:
        print(f"{args.id}: sin ficha en {RECORDS_DIR}/")
    print("\n## Commits")
    for c in related:
        kind = "revierte" if args.id in c["reverts"] else "cambio"
        print(f"{c['short']} {c['date']} [{kind}] {c['subject']}")
        for status, name in files_of(c["sha"]):
            print(f"    {status} {name}")


def cmd_verificar(args):
    """Detecta commits sin trailer y trailers sin ficha en el rango pedido."""
    records = load_records()
    allowed = None
    if args.rango:
        allowed = set(git_out("rev-list", args.rango).split())
    problems = []
    for c in history():
        if allowed is not None and c["sha"] not in allowed:
            continue
        ids = c["changes"] + c["reverts"]
        if not ids and len(c["parents"]) < 2:
            problems.append(f"{c['short']} sin trailer: {c['subject']}")
        for change_id in ids:
            if change_id not in records:
                problems.append(f"{c['short']} referencia {change_id}, que no tiene ficha")
        if len(c["changes"]) > 1:
            problems.append(f"{c['short']} mezcla varios cambios: {', '.join(c['changes'])}")
    dirty = git_out("status", "--porcelain")
    if dirty:
        problems.append("hay archivos sin commitear:\n" + dirty)
    if problems:
        print("\n".join(problems))
        return 1
    print("OK: todos los commits del rango están asociados a un cambio con ficha.")
    return 0


def cmd_rollback(args):
    records = load_records()
    commits = history()
    if args.iteracion:
        targets = [i for i, r in records.items() if r.get("iteracion") == args.iteracion]
        if not targets:
            raise CCError(f"no hay cambios en la iteración {args.iteracion}")
        targets = [i for i in targets if active_commits(i, commits)]
    else:
        targets = args.ids
        for change_id in targets:
            if not active_commits(change_id, commits):
                raise CCError(f"{change_id} no tiene commits aplicados en esta rama")
    if not targets:
        raise CCError("no hay nada aplicado para revertir")

    selected = {c["sha"] for i in targets for c in active_commits(i, commits)}
    plan = [c for c in commits if c["sha"] in selected]
    for c in plan:
        if len(c["parents"]) > 1:
            raise CCError(f"{c['short']} es un merge: revertirlo a mano con git revert -m")
        if not c["parents"]:
            raise CCError(f"{c['short']} es el commit inicial: no se puede revertir")
        others = set(c["changes"]) - set(targets)
        if others:
            raise CCError(f"{c['short']} también pertenece a {', '.join(sorted(others))}")

    touched = {name for c in plan for _, name in files_of(c["sha"])}
    print(f"Cambios a revertir: {', '.join(targets)}")
    print("Commits (en orden de reversión):")
    for c in plan:
        print(f"  {c['short']} {c['date']} {c['subject']}")
    later = []
    oldest = commits.index(plan[-1])
    for c in commits[:oldest]:
        if c["sha"] in selected or set(c["reverts"]) & set(targets):
            continue
        shared = sorted(touched & {n for _, n in files_of(c["sha"])})
        shared = [n for n in shared if not n.startswith(f"{RECORDS_DIR}/")]
        if shared:
            later.append(f"  {c['short']} {c['subject']} -> {', '.join(shared)}")
    if later:
        print("Aviso: commits posteriores tocan los mismos archivos (posible dependencia):")
        print("\n".join(later))
    for change_id in targets:
        body = records.get(change_id, {}).get("cuerpo", "")
        if "## Efectos fuera de git" in body:
            effects = body.split("## Efectos fuera de git", 1)[1].strip()
            print(f"Efectos fuera de git de {change_id} (el rollback NO los deshace):\n{effects}")

    if not args.ejecutar:
        print("\nSimulación: no se modificó nada. Repetir con --ejecutar para aplicar.")
        return 0

    if git_out("status", "--porcelain", "--untracked-files=no"):
        raise CCError("hay cambios sin commitear: commitear o guardar con git stash antes")
    root = str(repo_root())
    try:
        for c in plan:
            # Las fichas quedan fuera del parche: el registro sobrevive al rollback.
            patch = git(
                "-C", root, "diff", "--binary", "--full-index", "--no-renames",
                c["sha"], c["parents"][0], "--", ".", f":(exclude){RECORDS_DIR}",
            ).stdout
            if patch:
                git("-C", root, "apply", "--3way", "--index", "--whitespace=nowarn",
                    input_bytes=patch)
    except CCError as error:
        # El árbol estaba limpio antes de empezar, así que esto solo descarta el intento.
        git("-C", root, "reset", "--hard", "-q", "HEAD")
        raise CCError(
            f"conflicto al revertir {c['short']}; el repo quedó como estaba.\n{error}"
        ) from error

    if git("diff", "--cached", "--quiet", check=False).returncode == 0:
        raise CCError("la reversión no produce diferencias: no se creó ningún commit")
    command = ["commit", "-q", "-m", f"Rollback de {', '.join(targets)}"]
    if args.motivo:
        command += ["-m", args.motivo]
    for change_id in targets:
        command += ["--trailer", f"{REVERT_TRAILER}: {change_id}"]
    git(*command)
    print(f"\nRollback commiteado: {git_out('rev-parse', '--short', 'HEAD')} (sin push).")
    return 0


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Control de cambios sobre git")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("nuevo", help="crea la ficha de un cambio")
    p.add_argument("--titulo", required=True)
    p.add_argument("--descripcion", required=True)
    p.add_argument("--iteracion", required=True, help="por ejemplo sprint-4")
    p.add_argument("--hu", help="historia de usuario, por ejemplo HU3")
    p.add_argument("--autor", help="por defecto git config user.name")
    p.add_argument("--fuera-de-git", help="datos, runs o estado externo que el cambio genera")
    p.set_defaults(func=cmd_nuevo)

    p = sub.add_parser("listar", help="tabla de cambios y su estado")
    p.add_argument("--iteracion")
    p.set_defaults(func=cmd_listar)

    p = sub.add_parser("ver", help="ficha, commits y archivos de un cambio")
    p.add_argument("id")
    p.set_defaults(func=cmd_ver)

    p = sub.add_parser("verificar", help="busca commits sin trazabilidad")
    p.add_argument("--rango", help="rango de git, por ejemplo origin/main..HEAD")
    p.set_defaults(func=cmd_verificar)

    p = sub.add_parser("rollback", help="revierte cambios con un commit nuevo")
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("ids", nargs="*", default=[])
    group.add_argument("--iteracion")
    p.add_argument("--motivo")
    p.add_argument("--ejecutar", action="store_true", help="sin esta opción solo simula")
    p.set_defaults(func=cmd_rollback)

    args = parser.parse_args()
    try:
        return args.func(args) or 0
    except CCError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
