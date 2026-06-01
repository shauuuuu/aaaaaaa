"""
cli.py — Interfaz de línea de comandos del SBAC.
Uso: python -m sbac.cli <comando> [args]
  o: sbac <comando> [args]  (si instalado con pip)
"""

import sys
import argparse
from . import repository as repo


def cmd_init(args):
    try:
        path = repo.init_repository(args.path or ".")
        print(f"✔ Repositorio SBAC inicializado en '{path}'")
    except repo.RepositoryError as e:
        print(f"✘ Error: {e}", file=sys.stderr)
        sys.exit(1)


def cmd_add(args):
    try:
        added = repo.add_file(args.archivo)
        if added:
            print(f"✔ Archivo añadido al seguimiento: {args.archivo}")
        else:
            print(f"ℹ '{args.archivo}' ya estaba en seguimiento.")
    except repo.RepositoryError as e:
        print(f"✘ Error: {e}", file=sys.stderr)
        sys.exit(1)


def cmd_status(args):
    try:
        s = repo.get_status()
        print(f"Última versión: {s['last_version'] or 'ninguna'}\n")

        if s["modified"]:
            print("Modificados (pendientes de commit):")
            for f in s["modified"]:
                print(f"  M  {f}")
        if s["missing"]:
            print("Faltantes (en seguimiento pero eliminados):")
            for f in s["missing"]:
                print(f"  !  {f}")
        if not s["modified"] and not s["missing"]:
            print("Todo está al día. Nada por commitear.")

        if s["untracked"]:
            print("\nArchivos sin rastrear:")
            for f in s["untracked"][:10]:
                print(f"  ?  {f}")
            if len(s["untracked"]) > 10:
                print(f"  ... y {len(s['untracked']) - 10} más")
    except repo.RepositoryError as e:
        print(f"✘ Error: {e}", file=sys.stderr)
        sys.exit(1)


def cmd_commit(args):
    try:
        vid = repo.commit(args.mensaje, author=args.author or "usuario")
        print(f"✔ Commit creado: {vid} — \"{args.mensaje}\"")
    except repo.RepositoryError as e:
        print(f"✘ Error: {e}", file=sys.stderr)
        sys.exit(1)


def cmd_history(args):
    try:
        history = repo.get_history()
        if not history:
            print("No hay versiones en el historial.")
            return
        for c in history:
            print(f"  {c['id']}  {c['timestamp'][:19]}  [{c['author']}]  {c['message']}")
            print(f"         Archivos: {', '.join(c.get('files', []))}")
    except repo.RepositoryError as e:
        print(f"✘ Error: {e}", file=sys.stderr)
        sys.exit(1)


def cmd_checkout(args):
    try:
        restored = repo.checkout(args.version)
        print(f"✔ Restaurado a versión {args.version}")
        for f in restored:
            print(f"  ← {f}")
    except repo.RepositoryError as e:
        print(f"✘ Error: {e}", file=sys.stderr)
        sys.exit(1)


def cmd_baseline(args):
    try:
        vid = repo.create_baseline(args.nombre, args.version or None)
        print(f"✔ Línea base '{args.nombre}' creada apuntando a {vid}")
    except repo.RepositoryError as e:
        print(f"✘ Error: {e}", file=sys.stderr)
        sys.exit(1)


def cmd_list_baselines(args):
    try:
        baselines = repo.list_baselines()
        if not baselines:
            print("No hay líneas base definidas.")
            return
        print("Líneas base disponibles:")
        for name, info in baselines.items():
            print(f"  {name:20s}  → {info['version_id']}  ({info['created_at'][:19]})")
    except repo.RepositoryError as e:
        print(f"✘ Error: {e}", file=sys.stderr)
        sys.exit(1)


def cmd_diff(args):
    try:
        diffs = repo.diff_versions(args.v1, args.v2, args.archivo or None)
        if not diffs:
            print("No hay diferencias o no se encontraron archivos.")
            return
        for filepath, lines in diffs.items():
            print(f"\n--- {filepath} ---")
            if not lines:
                print("  (sin cambios)")
            else:
                for line in lines:
                    print(line, end="")
    except repo.RepositoryError as e:
        print(f"✘ Error: {e}", file=sys.stderr)
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        prog="sbac",
        description="Sistema Básico de Administración de Configuración (SBAC)",
    )
    sub = parser.add_subparsers(dest="comando", required=True)

    # init
    p_init = sub.add_parser("init", help="Inicializar repositorio")
    p_init.add_argument("path", nargs="?", default=".", help="Directorio (default: .)")
    p_init.set_defaults(func=cmd_init)

    # add
    p_add = sub.add_parser("add", help="Añadir archivo al seguimiento")
    p_add.add_argument("archivo", help="Ruta del archivo")
    p_add.set_defaults(func=cmd_add)

    # status
    p_status = sub.add_parser("status", help="Ver estado del repositorio")
    p_status.set_defaults(func=cmd_status)

    # commit
    p_commit = sub.add_parser("commit", help="Crear nueva versión")
    p_commit.add_argument("mensaje", help="Mensaje descriptivo")
    p_commit.add_argument("--author", help="Nombre del autor", default="usuario")
    p_commit.set_defaults(func=cmd_commit)

    # history
    p_hist = sub.add_parser("history", help="Ver historial de versiones")
    p_hist.set_defaults(func=cmd_history)

    # checkout
    p_checkout = sub.add_parser("checkout", help="Restaurar a una versión")
    p_checkout.add_argument("version", help="ID de versión (ej: v0001)")
    p_checkout.set_defaults(func=cmd_checkout)

    # baseline
    p_baseline = sub.add_parser("baseline", help="Marcar versión como línea base")
    p_baseline.add_argument("nombre", help="Nombre de la línea base")
    p_baseline.add_argument("--version", help="ID de versión (default: última)")
    p_baseline.set_defaults(func=cmd_baseline)

    # list-baselines
    p_lb = sub.add_parser("list-baselines", help="Listar líneas base")
    p_lb.set_defaults(func=cmd_list_baselines)

    # diff
    p_diff = sub.add_parser("diff", help="Ver diferencias entre versiones")
    p_diff.add_argument("v1", help="Primera versión")
    p_diff.add_argument("v2", help="Segunda versión")
    p_diff.add_argument("--archivo", help="Comparar solo un archivo específico")
    p_diff.set_defaults(func=cmd_diff)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
