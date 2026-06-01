"""
repository.py — Núcleo del SBAC.
Gestiona el repositorio: inicialización, seguimiento de archivos,
commits, historial, líneas base y diff.
"""

import os
import json
import shutil
import hashlib
import datetime
import difflib
from pathlib import Path


SBAC_DIR = ".sbac"
VERSIONS_DIR = "versions"
METADATA_FILE = "metadata.json"
INDEX_FILE = "index.json"
BASELINES_FILE = "baselines.json"


def _sbac_path(*parts):
    return Path(SBAC_DIR).joinpath(*parts)


def _load_json(path: Path, default):
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return default


def _save_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def _hash_file(filepath: str) -> str:
    """SHA-256 del contenido del archivo."""
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


# ─── Repositorio ───────────────────────────────────────────────────────────────

class RepositoryError(Exception):
    pass


def init_repository(path: str = ".") -> str:
    """Inicializa un repositorio SBAC en el directorio dado."""
    repo_dir = Path(path) / SBAC_DIR
    if repo_dir.exists():
        raise RepositoryError(f"Ya existe un repositorio SBAC en '{path}'.")

    (repo_dir / VERSIONS_DIR).mkdir(parents=True)
    _save_json(repo_dir / METADATA_FILE, {
        "created_at": datetime.datetime.now().isoformat(),
        "version_count": 0,
    })
    _save_json(repo_dir / INDEX_FILE, {"tracked": []})
    _save_json(repo_dir / BASELINES_FILE, {})
    return str(repo_dir)


def _require_repo():
    if not Path(SBAC_DIR).exists():
        raise RepositoryError("No se encontró repositorio SBAC. Ejecuta 'sbac init' primero.")


def add_file(filepath: str):
    """Añade un archivo al índice de seguimiento."""
    _require_repo()
    p = Path(filepath)
    if not p.exists():
        raise RepositoryError(f"Archivo no encontrado: '{filepath}'")

    index = _load_json(_sbac_path(INDEX_FILE), {"tracked": []})
    rel = str(p.resolve().relative_to(Path(".").resolve()))

    if rel not in index["tracked"]:
        index["tracked"].append(rel)
        _save_json(_sbac_path(INDEX_FILE), index)
        return True  # añadido
    return False  # ya estaba


def get_status() -> dict:
    """
    Devuelve el estado del repositorio:
      - tracked: archivos en seguimiento
      - modified: modificados desde el último commit
      - untracked: archivos en el directorio no rastreados
      - missing: rastreados pero ya no existen
    """
    _require_repo()
    index = _load_json(_sbac_path(INDEX_FILE), {"tracked": []})
    meta = _load_json(_sbac_path(METADATA_FILE), {})
    last_version = meta.get("last_version")

    tracked = index["tracked"]
    modified = []
    missing = []

    if last_version:
        version_dir = _sbac_path(VERSIONS_DIR, last_version)
        snap = _load_json(version_dir / "snapshot.json", {})
        for rel in tracked:
            if not Path(rel).exists():
                missing.append(rel)
            elif snap.get(rel) != _hash_file(rel):
                modified.append(rel)
    else:
        for rel in tracked:
            if not Path(rel).exists():
                missing.append(rel)
            else:
                modified.append(rel)  # todo es "nuevo" si no hay commits

    # Archivos en el directorio actual no rastreados
    all_files = [str(p) for p in Path(".").rglob("*")
                 if p.is_file() and SBAC_DIR not in p.parts]
    untracked = [f for f in all_files if f not in tracked]

    return {
        "tracked": tracked,
        "modified": modified,
        "missing": missing,
        "untracked": untracked,
        "last_version": last_version,
    }


def commit(message: str, author: str = "usuario") -> str:
    """
    Crea una nueva versión snapshot de todos los archivos rastreados.
    Devuelve el ID de la versión creada.
    """
    _require_repo()
    if not message or not message.strip():
        raise RepositoryError("El mensaje del commit no puede estar vacío.")

    index = _load_json(_sbac_path(INDEX_FILE), {"tracked": []})
    tracked = index["tracked"]
    if not tracked:
        raise RepositoryError("No hay archivos en seguimiento. Usa 'sbac add <archivo>' primero.")

    meta = _load_json(_sbac_path(METADATA_FILE), {})
    version_count = meta.get("version_count", 0) + 1
    version_id = f"v{version_count:04d}"
    timestamp = datetime.datetime.now().isoformat()

    version_dir = _sbac_path(VERSIONS_DIR, version_id)
    version_dir.mkdir(parents=True)

    snapshot = {}
    for rel in tracked:
        p = Path(rel)
        if p.exists():
            dest = version_dir / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dest)
            snapshot[rel] = _hash_file(rel)

    _save_json(version_dir / "snapshot.json", snapshot)
    _save_json(version_dir / "commit.json", {
        "id": version_id,
        "message": message,
        "author": author,
        "timestamp": timestamp,
        "files": list(snapshot.keys()),
        "parent": meta.get("last_version"),
    })

    meta["version_count"] = version_count
    meta["last_version"] = version_id
    _save_json(_sbac_path(METADATA_FILE), meta)
    return version_id


def get_history() -> list:
    """Devuelve la lista de commits ordenados del más reciente al más antiguo."""
    _require_repo()
    versions_dir = _sbac_path(VERSIONS_DIR)
    history = []
    if not versions_dir.exists():
        return history

    for vdir in sorted(versions_dir.iterdir(), reverse=True):
        cfile = vdir / "commit.json"
        if cfile.exists():
            history.append(_load_json(cfile, {}))
    return history


def checkout(version_id: str):
    """Restaura los archivos rastreados a la versión indicada."""
    _require_repo()
    version_dir = _sbac_path(VERSIONS_DIR, version_id)
    if not version_dir.exists():
        raise RepositoryError(f"Versión '{version_id}' no encontrada.")

    snapshot = _load_json(version_dir / "snapshot.json", {})
    for rel, _ in snapshot.items():
        src = version_dir / rel
        dst = Path(rel)
        if src.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)

    meta = _load_json(_sbac_path(METADATA_FILE), {})
    meta["last_version"] = version_id
    _save_json(_sbac_path(METADATA_FILE), meta)
    return list(snapshot.keys())


def create_baseline(name: str, version_id: str = None) -> str:
    """Marca una versión como línea base. Si no se especifica versión, usa la última."""
    _require_repo()
    meta = _load_json(_sbac_path(METADATA_FILE), {})
    target = version_id or meta.get("last_version")
    if not target:
        raise RepositoryError("No hay versiones disponibles para marcar como línea base.")

    version_dir = _sbac_path(VERSIONS_DIR, target)
    if not version_dir.exists():
        raise RepositoryError(f"Versión '{target}' no encontrada.")

    baselines = _load_json(_sbac_path(BASELINES_FILE), {})
    if name in baselines:
        raise RepositoryError(f"Ya existe una línea base con el nombre '{name}'.")

    baselines[name] = {
        "version_id": target,
        "created_at": datetime.datetime.now().isoformat(),
        "name": name,
    }
    _save_json(_sbac_path(BASELINES_FILE), baselines)
    return target


def list_baselines() -> dict:
    _require_repo()
    return _load_json(_sbac_path(BASELINES_FILE), {})


def diff_versions(version_a: str, version_b: str, filepath: str = None) -> dict:
    """
    Compara dos versiones. Si se especifica filepath, solo compara ese archivo.
    Devuelve un dict {archivo: [líneas de diff unificado]}.
    """
    _require_repo()
    dir_a = _sbac_path(VERSIONS_DIR, version_a)
    dir_b = _sbac_path(VERSIONS_DIR, version_b)

    for vid, vdir in [(version_a, dir_a), (version_b, dir_b)]:
        if not vdir.exists():
            raise RepositoryError(f"Versión '{vid}' no encontrada.")

    snap_a = _load_json(dir_a / "snapshot.json", {})
    snap_b = _load_json(dir_b / "snapshot.json", {})
    all_files = set(snap_a) | set(snap_b)
    if filepath:
        all_files = {filepath} & all_files

    results = {}
    for rel in sorted(all_files):
        file_a = dir_a / rel
        file_b = dir_b / rel
        lines_a = file_a.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True) if file_a.exists() else []
        lines_b = file_b.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True) if file_b.exists() else []
        diff = list(difflib.unified_diff(lines_a, lines_b,
                                         fromfile=f"{version_a}/{rel}",
                                         tofile=f"{version_b}/{rel}"))
        results[rel] = diff
    return results


def get_version_info(version_id: str) -> dict:
    _require_repo()
    version_dir = _sbac_path(VERSIONS_DIR, version_id)
    if not version_dir.exists():
        raise RepositoryError(f"Versión '{version_id}' no encontrada.")
    return _load_json(version_dir / "commit.json", {})
