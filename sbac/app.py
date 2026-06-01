"""
app.py — Interfaz web del SBAC usando Flask.
Ejecutar: python app.py  (desde el directorio del proyecto)
"""

import os
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from sbac import repository as repo

app = Flask(__name__)
app.secret_key = "sbac-secret-2024"


def safe_repo(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs), None
    except repo.RepositoryError as e:
        return None, str(e)
    except Exception as e:
        return None, f"Error inesperado: {e}"


# ─── Rutas ────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    status, err = safe_repo(repo.get_status)
    history, _ = safe_repo(repo.get_history)
    baselines, _ = safe_repo(repo.list_baselines)
    return render_template("index.html",
                           status=status,
                           history=history or [],
                           baselines=baselines or {},
                           repo_error=err)


@app.route("/init", methods=["POST"])
def init():
    _, err = safe_repo(repo.init_repository, ".")
    if err:
        flash(f"Error: {err}", "error")
    else:
        flash("Repositorio inicializado correctamente.", "success")
    return redirect(url_for("index"))


@app.route("/add", methods=["POST"])
def add():
    filepath = request.form.get("filepath", "").strip()
    if not filepath:
        flash("Debes especificar un archivo.", "error")
        return redirect(url_for("index"))
    added, err = safe_repo(repo.add_file, filepath)
    if err:
        flash(f"Error: {err}", "error")
    elif added:
        flash(f"Archivo '{filepath}' añadido al seguimiento.", "success")
    else:
        flash(f"'{filepath}' ya estaba en seguimiento.", "info")
    return redirect(url_for("index"))


@app.route("/commit", methods=["POST"])
def commit():
    message = request.form.get("message", "").strip()
    author = request.form.get("author", "usuario").strip() or "usuario"
    if not message:
        flash("El mensaje del commit es obligatorio.", "error")
        return redirect(url_for("index"))
    vid, err = safe_repo(repo.commit, message, author)
    if err:
        flash(f"Error: {err}", "error")
    else:
        flash(f"Commit {vid} creado: \"{message}\"", "success")
    return redirect(url_for("index"))


@app.route("/checkout", methods=["POST"])
def checkout():
    version_id = request.form.get("version_id", "").strip()
    if not version_id:
        flash("Debes especificar una versión.", "error")
        return redirect(url_for("index"))
    restored, err = safe_repo(repo.checkout, version_id)
    if err:
        flash(f"Error: {err}", "error")
    else:
        flash(f"Restaurado a versión {version_id}. Archivos: {', '.join(restored)}", "success")
    return redirect(url_for("index"))


@app.route("/baseline", methods=["POST"])
def baseline():
    name = request.form.get("name", "").strip()
    version_id = request.form.get("version_id", "").strip() or None
    if not name:
        flash("El nombre de la línea base es obligatorio.", "error")
        return redirect(url_for("index"))
    vid, err = safe_repo(repo.create_baseline, name, version_id)
    if err:
        flash(f"Error: {err}", "error")
    else:
        flash(f"Línea base '{name}' creada → {vid}", "success")
    return redirect(url_for("index"))


@app.route("/diff")
def diff():
    v1 = request.args.get("v1", "").strip()
    v2 = request.args.get("v2", "").strip()
    filepath = request.args.get("filepath", "").strip() or None
    diffs = {}
    err = None
    if v1 and v2:
        diffs, err = safe_repo(repo.diff_versions, v1, v2, filepath)
        diffs = diffs or {}
    history, _ = safe_repo(repo.get_history)
    return render_template("diff.html",
                           diffs=diffs,
                           v1=v1, v2=v2,
                           history=history or [],
                           error=err)


@app.route("/api/status")
def api_status():
    status, err = safe_repo(repo.get_status)
    if err:
        return jsonify({"error": err}), 400
    return jsonify(status)


@app.route("/api/history")
def api_history():
    history, err = safe_repo(repo.get_history)
    if err:
        return jsonify({"error": err}), 400
    return jsonify(history)


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
