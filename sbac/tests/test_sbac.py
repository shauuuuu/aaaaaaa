"""
tests/test_sbac.py — Suite completa de pruebas del SBAC.

Incluye:
  - Pruebas unitarias por componente
  - Pruebas de integración de flujo completo
  - Pruebas de regresión básicas
  - Pruebas de manejo de errores

Ejecutar: pytest tests/test_sbac.py -v
"""

import os
import sys
import shutil
import tempfile
import pytest
from pathlib import Path

# Agregar el directorio raíz al path
sys.path.insert(0, str(Path(__file__).parent.parent))
from sbac import repository as repo


# ─── Fixture base ─────────────────────────────────────────────────────────────

@pytest.fixture(autouse=True)
def repo_dir(tmp_path, monkeypatch):
    """
    Crea un directorio temporal limpio y cambia el cwd a él.
    Cada prueba arranca con un directorio vacío sin repositorio.
    """
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _create_file(name: str, content: str = "contenido inicial\n") -> Path:
    """Helper: crea un archivo de prueba en el cwd."""
    p = Path(name)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    return p


# ══════════════════════════════════════════════════════════════════════════════
# 1. PRUEBAS UNITARIAS — Inicialización del Repositorio
# ══════════════════════════════════════════════════════════════════════════════

class TestInitRepository:
    """UT-INIT: pruebas unitarias de init_repository."""

    def test_init_crea_directorio_sbac(self, repo_dir):
        """UT-INIT-01: init crea el directorio .sbac."""
        repo.init_repository(".")
        assert (repo_dir / ".sbac").is_dir()

    def test_init_crea_archivo_metadata(self, repo_dir):
        """UT-INIT-02: init crea metadata.json con campos requeridos."""
        repo.init_repository(".")
        meta_path = repo_dir / ".sbac" / "metadata.json"
        assert meta_path.exists()
        import json
        meta = json.loads(meta_path.read_text())
        assert "created_at" in meta
        assert meta["version_count"] == 0

    def test_init_crea_index_vacio(self, repo_dir):
        """UT-INIT-03: init crea index.json con lista vacía de tracked."""
        repo.init_repository(".")
        import json
        idx = json.loads((repo_dir / ".sbac" / "index.json").read_text())
        assert idx["tracked"] == []

    def test_init_crea_baselines_vacias(self, repo_dir):
        """UT-INIT-04: init crea baselines.json vacío."""
        repo.init_repository(".")
        import json
        bl = json.loads((repo_dir / ".sbac" / "baselines.json").read_text())
        assert bl == {}

    def test_init_doble_lanza_error(self, repo_dir):
        """UT-INIT-05: inicializar dos veces lanza RepositoryError."""
        repo.init_repository(".")
        with pytest.raises(repo.RepositoryError, match="Ya existe"):
            repo.init_repository(".")

    def test_init_subdirectorio(self, repo_dir):
        """UT-INIT-06: init en un subdirectorio funciona correctamente."""
        subdir = repo_dir / "subproyecto"
        subdir.mkdir()
        result = repo.init_repository(str(subdir))
        assert (subdir / ".sbac").is_dir()


# ══════════════════════════════════════════════════════════════════════════════
# 2. PRUEBAS UNITARIAS — Añadir Archivos
# ══════════════════════════════════════════════════════════════════════════════

class TestAddFile:
    """UT-ADD: pruebas unitarias de add_file."""

    def test_add_archivo_existente(self, repo_dir):
        """UT-ADD-01: añadir un archivo existente retorna True."""
        repo.init_repository(".")
        _create_file("main.py")
        result = repo.add_file("main.py")
        assert result is True

    def test_add_actualiza_index(self, repo_dir):
        """UT-ADD-02: el archivo queda registrado en el índice."""
        repo.init_repository(".")
        _create_file("app.py")
        repo.add_file("app.py")
        import json
        idx = json.loads((repo_dir / ".sbac" / "index.json").read_text())
        # Verificar que la ruta absoluta o relativa está en tracked
        assert any("app.py" in t for t in idx["tracked"])

    def test_add_duplicado_retorna_false(self, repo_dir):
        """UT-ADD-03: añadir el mismo archivo dos veces retorna False."""
        repo.init_repository(".")
        _create_file("utils.py")
        repo.add_file("utils.py")
        result = repo.add_file("utils.py")
        assert result is False

    def test_add_archivo_inexistente_lanza_error(self, repo_dir):
        """UT-ADD-04: añadir archivo que no existe lanza RepositoryError."""
        repo.init_repository(".")
        with pytest.raises(repo.RepositoryError, match="no encontrado"):
            repo.add_file("noexiste.py")

    def test_add_sin_repo_lanza_error(self, repo_dir):
        """UT-ADD-05: add sin repositorio inicializado lanza RepositoryError."""
        _create_file("archivo.py")
        with pytest.raises(repo.RepositoryError, match="No se encontró repositorio"):
            repo.add_file("archivo.py")

    def test_add_multiples_archivos(self, repo_dir):
        """UT-ADD-06: añadir varios archivos distintos funciona."""
        repo.init_repository(".")
        for name in ["a.py", "b.py", "c.py"]:
            _create_file(name)
            assert repo.add_file(name) is True

    def test_add_archivo_en_subdirectorio(self, repo_dir):
        """UT-ADD-07: añadir archivo en subdirectorio funciona."""
        repo.init_repository(".")
        _create_file("src/modulo.py", "# módulo\n")
        result = repo.add_file("src/modulo.py")
        assert result is True


# ══════════════════════════════════════════════════════════════════════════════
# 3. PRUEBAS UNITARIAS — Status
# ══════════════════════════════════════════════════════════════════════════════

class TestStatus:
    """UT-STATUS: pruebas unitarias de get_status."""

    def test_status_sin_commits_todos_modificados(self, repo_dir):
        """UT-STATUS-01: archivos añadidos antes del primer commit aparecen como modificados."""
        repo.init_repository(".")
        _create_file("main.py")
        repo.add_file("main.py")
        s = repo.get_status()
        assert "main.py" in str(s["modified"])

    def test_status_tras_commit_limpio(self, repo_dir):
        """UT-STATUS-02: tras un commit, el status no muestra modificados."""
        repo.init_repository(".")
        _create_file("main.py")
        repo.add_file("main.py")
        repo.commit("commit inicial")
        s = repo.get_status()
        assert s["modified"] == []

    def test_status_detecta_modificacion(self, repo_dir):
        """UT-STATUS-03: modificar un archivo después del commit lo muestra como modificado."""
        repo.init_repository(".")
        f = _create_file("main.py", "v1\n")
        repo.add_file("main.py")
        repo.commit("v1")
        f.write_text("v2\n", encoding="utf-8")  # modificar
        s = repo.get_status()
        assert any("main.py" in t for t in s["modified"])

    def test_status_detecta_archivo_faltante(self, repo_dir):
        """UT-STATUS-04: eliminar un archivo rastreado lo muestra como faltante."""
        repo.init_repository(".")
        f = _create_file("main.py")
        repo.add_file("main.py")
        repo.commit("inicial")
        f.unlink()
        s = repo.get_status()
        assert any("main.py" in t for t in s["missing"])

    def test_status_sin_repo_lanza_error(self, repo_dir):
        """UT-STATUS-05: status sin repositorio lanza RepositoryError."""
        with pytest.raises(repo.RepositoryError):
            repo.get_status()

    def test_status_incluye_last_version(self, repo_dir):
        """UT-STATUS-06: status incluye el ID de la última versión."""
        repo.init_repository(".")
        _create_file("f.py")
        repo.add_file("f.py")
        repo.commit("primer commit")
        s = repo.get_status()
        assert s["last_version"] == "v0001"


# ══════════════════════════════════════════════════════════════════════════════
# 4. PRUEBAS UNITARIAS — Commit
# ══════════════════════════════════════════════════════════════════════════════

class TestCommit:
    """UT-COMMIT: pruebas unitarias de commit."""

    def test_commit_retorna_version_id(self, repo_dir):
        """UT-COMMIT-01: commit devuelve el ID de versión (v0001, v0002...)."""
        repo.init_repository(".")
        _create_file("f.py")
        repo.add_file("f.py")
        vid = repo.commit("primer commit")
        assert vid == "v0001"

    def test_commit_incrementa_version(self, repo_dir):
        """UT-COMMIT-02: commits sucesivos incrementan el ID."""
        repo.init_repository(".")
        _create_file("f.py", "v1\n")
        repo.add_file("f.py")
        repo.commit("v1")
        Path("f.py").write_text("v2\n")
        v2 = repo.commit("v2")
        assert v2 == "v0002"

    def test_commit_mensaje_vacio_lanza_error(self, repo_dir):
        """UT-COMMIT-03: mensaje vacío lanza RepositoryError."""
        repo.init_repository(".")
        _create_file("f.py")
        repo.add_file("f.py")
        with pytest.raises(repo.RepositoryError, match="vacío"):
            repo.commit("")

    def test_commit_sin_archivos_lanza_error(self, repo_dir):
        """UT-COMMIT-04: commit sin archivos en seguimiento lanza RepositoryError."""
        repo.init_repository(".")
        with pytest.raises(repo.RepositoryError, match="seguimiento"):
            repo.commit("sin archivos")

    def test_commit_crea_directorio_version(self, repo_dir):
        """UT-COMMIT-05: commit crea directorio de versión en .sbac/versions/."""
        repo.init_repository(".")
        _create_file("f.py")
        repo.add_file("f.py")
        repo.commit("test")
        assert (repo_dir / ".sbac" / "versions" / "v0001").is_dir()

    def test_commit_guarda_autor(self, repo_dir):
        """UT-COMMIT-06: el autor se guarda correctamente en el commit."""
        repo.init_repository(".")
        _create_file("f.py")
        repo.add_file("f.py")
        repo.commit("test", author="Angel")
        info = repo.get_version_info("v0001")
        assert info["author"] == "Angel"

    def test_commit_guarda_snapshot(self, repo_dir):
        """UT-COMMIT-07: el snapshot guarda el hash del archivo."""
        repo.init_repository(".")
        _create_file("f.py", "hola\n")
        repo.add_file("f.py")
        repo.commit("snapshot test")
        import json
        snap = json.loads((repo_dir / ".sbac" / "versions" / "v0001" / "snapshot.json").read_text())
        assert len(snap) == 1


# ══════════════════════════════════════════════════════════════════════════════
# 5. PRUEBAS UNITARIAS — Historial
# ══════════════════════════════════════════════════════════════════════════════

class TestHistory:
    """UT-HIST: pruebas unitarias de get_history."""

    def test_historial_vacio(self, repo_dir):
        """UT-HIST-01: historial vacío si no hay commits."""
        repo.init_repository(".")
        assert repo.get_history() == []

    def test_historial_un_commit(self, repo_dir):
        """UT-HIST-02: historial con un commit tiene un elemento."""
        repo.init_repository(".")
        _create_file("f.py")
        repo.add_file("f.py")
        repo.commit("único")
        h = repo.get_history()
        assert len(h) == 1
        assert h[0]["message"] == "único"

    def test_historial_orden_descendente(self, repo_dir):
        """UT-HIST-03: historial ordenado del más reciente al más antiguo."""
        repo.init_repository(".")
        f = _create_file("f.py", "v1\n")
        repo.add_file("f.py")
        repo.commit("primero")
        f.write_text("v2\n")
        repo.commit("segundo")
        h = repo.get_history()
        assert h[0]["id"] == "v0002"
        assert h[1]["id"] == "v0001"

    def test_historial_sin_repo_lanza_error(self, repo_dir):
        """UT-HIST-04: historial sin repositorio lanza RepositoryError."""
        with pytest.raises(repo.RepositoryError):
            repo.get_history()


# ══════════════════════════════════════════════════════════════════════════════
# 6. PRUEBAS UNITARIAS — Checkout
# ══════════════════════════════════════════════════════════════════════════════

class TestCheckout:
    """UT-CHECKOUT: pruebas unitarias de checkout."""

    def test_checkout_restaura_contenido(self, repo_dir):
        """UT-CHECKOUT-01: checkout restaura el contenido original del archivo."""
        repo.init_repository(".")
        f = _create_file("f.py", "versión 1\n")
        repo.add_file("f.py")
        repo.commit("v1")
        f.write_text("versión 2\n")
        repo.commit("v2")
        repo.checkout("v0001")
        assert f.read_text() == "versión 1\n"

    def test_checkout_version_inexistente_lanza_error(self, repo_dir):
        """UT-CHECKOUT-02: checkout de versión inexistente lanza RepositoryError."""
        repo.init_repository(".")
        _create_file("f.py")
        repo.add_file("f.py")
        repo.commit("v1")
        with pytest.raises(repo.RepositoryError, match="no encontrada"):
            repo.checkout("v9999")

    def test_checkout_retorna_lista_archivos(self, repo_dir):
        """UT-CHECKOUT-03: checkout devuelve lista de archivos restaurados."""
        repo.init_repository(".")
        _create_file("f.py")
        repo.add_file("f.py")
        repo.commit("v1")
        restored = repo.checkout("v0001")
        assert isinstance(restored, list)
        assert len(restored) >= 1

    def test_checkout_sin_repo_lanza_error(self, repo_dir):
        """UT-CHECKOUT-04: checkout sin repositorio lanza RepositoryError."""
        with pytest.raises(repo.RepositoryError):
            repo.checkout("v0001")


# ══════════════════════════════════════════════════════════════════════════════
# 7. PRUEBAS UNITARIAS — Líneas Base
# ══════════════════════════════════════════════════════════════════════════════

class TestBaselines:
    """UT-BL: pruebas unitarias de líneas base."""

    def test_crear_baseline_exitosa(self, repo_dir):
        """UT-BL-01: crear línea base retorna el ID de versión."""
        repo.init_repository(".")
        _create_file("f.py")
        repo.add_file("f.py")
        repo.commit("v1")
        vid = repo.create_baseline("release-1.0")
        assert vid == "v0001"

    def test_baseline_queda_registrada(self, repo_dir):
        """UT-BL-02: la línea base queda en el archivo baselines.json."""
        repo.init_repository(".")
        _create_file("f.py")
        repo.add_file("f.py")
        repo.commit("v1")
        repo.create_baseline("alpha")
        bls = repo.list_baselines()
        assert "alpha" in bls

    def test_baseline_nombre_duplicado_lanza_error(self, repo_dir):
        """UT-BL-03: crear baseline con nombre ya existente lanza RepositoryError."""
        repo.init_repository(".")
        _create_file("f.py")
        repo.add_file("f.py")
        repo.commit("v1")
        repo.create_baseline("v1.0")
        with pytest.raises(repo.RepositoryError, match="Ya existe"):
            repo.create_baseline("v1.0")

    def test_baseline_sin_commits_lanza_error(self, repo_dir):
        """UT-BL-04: crear baseline sin commits previos lanza RepositoryError."""
        repo.init_repository(".")
        with pytest.raises(repo.RepositoryError, match="versiones disponibles"):
            repo.create_baseline("vacia")

    def test_list_baselines_vacia(self, repo_dir):
        """UT-BL-05: listar sin baselines devuelve dict vacío."""
        repo.init_repository(".")
        assert repo.list_baselines() == {}

    def test_baseline_version_especifica(self, repo_dir):
        """UT-BL-06: baseline puede apuntar a una versión específica."""
        repo.init_repository(".")
        f = _create_file("f.py", "v1\n")
        repo.add_file("f.py")
        repo.commit("v1")
        f.write_text("v2\n")
        repo.commit("v2")
        vid = repo.create_baseline("estable", version_id="v0001")
        assert vid == "v0001"
        bls = repo.list_baselines()
        assert bls["estable"]["version_id"] == "v0001"


# ══════════════════════════════════════════════════════════════════════════════
# 8. PRUEBAS UNITARIAS — Diff
# ══════════════════════════════════════════════════════════════════════════════

class TestDiff:
    """UT-DIFF: pruebas unitarias de diff_versions."""

    def test_diff_detecta_linea_agregada(self, repo_dir):
        """UT-DIFF-01: diff detecta línea añadida entre versiones."""
        repo.init_repository(".")
        f = _create_file("f.py", "linea1\n")
        repo.add_file("f.py")
        repo.commit("v1")
        f.write_text("linea1\nlinea2\n")
        repo.commit("v2")
        diffs = repo.diff_versions("v0001", "v0002")
        all_diff = "".join("".join(lines) for lines in diffs.values())
        assert "+linea2" in all_diff

    def test_diff_detecta_linea_eliminada(self, repo_dir):
        """UT-DIFF-02: diff detecta línea eliminada."""
        repo.init_repository(".")
        f = _create_file("f.py", "linea1\nlinea2\n")
        repo.add_file("f.py")
        repo.commit("v1")
        f.write_text("linea1\n")
        repo.commit("v2")
        diffs = repo.diff_versions("v0001", "v0002")
        all_diff = "".join("".join(lines) for lines in diffs.values())
        assert "-linea2" in all_diff

    def test_diff_sin_cambios_vacio(self, repo_dir):
        """UT-DIFF-03: diff sin cambios devuelve lista vacía para el archivo."""
        repo.init_repository(".")
        _create_file("f.py", "mismo\n")
        repo.add_file("f.py")
        repo.commit("v1")
        repo.commit("v2 sin cambios")
        diffs = repo.diff_versions("v0001", "v0002")
        # Puede estar vacío o tener lista vacía por archivo
        for lines in diffs.values():
            assert lines == []

    def test_diff_version_inexistente_lanza_error(self, repo_dir):
        """UT-DIFF-04: diff con versión inexistente lanza RepositoryError."""
        repo.init_repository(".")
        _create_file("f.py")
        repo.add_file("f.py")
        repo.commit("v1")
        with pytest.raises(repo.RepositoryError, match="no encontrada"):
            repo.diff_versions("v0001", "v9999")

    def test_diff_archivo_especifico(self, repo_dir):
        """UT-DIFF-05: diff filtrado por archivo específico."""
        repo.init_repository(".")
        f = _create_file("f.py", "hola\n")
        g = _create_file("g.py", "mundo\n")
        repo.add_file("f.py")
        repo.add_file("g.py")
        repo.commit("v1")
        f.write_text("adios\n")
        repo.commit("v2")
        diffs = repo.diff_versions("v0001", "v0002", "f.py")
        assert len(diffs) == 1


# ══════════════════════════════════════════════════════════════════════════════
# 9. PRUEBAS DE INTEGRACIÓN — Flujo completo
# ══════════════════════════════════════════════════════════════════════════════

class TestIntegracion:
    """IT: pruebas de integración de flujo completo."""

    def test_flujo_basico_completo(self, repo_dir):
        """IT-01: flujo init → add → commit → status → history → checkout."""
        # Init
        repo.init_repository(".")
        # Add
        f = _create_file("main.py", "print('hola')\n")
        repo.add_file("main.py")
        # Status antes del commit
        s = repo.get_status()
        assert any("main.py" in t for t in s["modified"])
        # Commit
        v1 = repo.commit("commit inicial", author="Angel")
        assert v1 == "v0001"
        # Status después del commit
        s2 = repo.get_status()
        assert s2["modified"] == []
        # Modificar y segundo commit
        f.write_text("print('mundo')\n")
        v2 = repo.commit("segundo commit")
        assert v2 == "v0002"
        # History
        h = repo.get_history()
        assert len(h) == 2
        # Checkout al v1
        repo.checkout("v0001")
        assert f.read_text() == "print('hola')\n"

    def test_flujo_baseline_y_diff(self, repo_dir):
        """IT-02: flujo con baseline y diff entre versiones."""
        repo.init_repository(".")
        f = _create_file("app.py", "v1\n")
        repo.add_file("app.py")
        repo.commit("v1")
        repo.create_baseline("release-1.0")
        f.write_text("v2\n")
        repo.commit("v2")
        repo.create_baseline("release-2.0")
        bls = repo.list_baselines()
        assert len(bls) == 2
        diffs = repo.diff_versions("v0001", "v0002")
        all_diff = "".join("".join(l) for l in diffs.values())
        assert "+v2" in all_diff
        assert "-v1" in all_diff

    def test_flujo_multiples_archivos(self, repo_dir):
        """IT-03: flujo con múltiples archivos en seguimiento."""
        repo.init_repository(".")
        files = {}
        for name in ["a.py", "b.py", "c.py"]:
            files[name] = _create_file(name, f"# {name}\n")
            repo.add_file(name)
        repo.commit("tres archivos")
        s = repo.get_status()
        assert s["modified"] == []
        assert len(s["tracked"]) == 3

    def test_checkout_y_recomit(self, repo_dir):
        """IT-04: checkout a versión anterior, modificar y hacer nuevo commit."""
        repo.init_repository(".")
        f = _create_file("f.py", "original\n")
        repo.add_file("f.py")
        repo.commit("v1")
        f.write_text("modificado\n")
        repo.commit("v2")
        # Volver a v1
        repo.checkout("v0001")
        assert f.read_text() == "original\n"
        # Hacer nuevo commit desde v1
        f.write_text("rama alternativa\n")
        v3 = repo.commit("v3 alternativa")
        assert v3 == "v0003"


# ══════════════════════════════════════════════════════════════════════════════
# 10. PRUEBAS DE REGRESIÓN
# ══════════════════════════════════════════════════════════════════════════════

class TestRegresion:
    """RT: pruebas de regresión — validan correcciones de bugs conocidos."""

    def test_regression_hash_cambia_con_contenido(self, repo_dir):
        """RT-01: el hash de snapshot debe cambiar cuando cambia el contenido."""
        repo.init_repository(".")
        f = _create_file("f.py", "v1\n")
        repo.add_file("f.py")
        repo.commit("v1")
        import json
        snap1 = json.loads((repo_dir / ".sbac" / "versions" / "v0001" / "snapshot.json").read_text())
        f.write_text("v2\n")
        repo.commit("v2")
        snap2 = json.loads((repo_dir / ".sbac" / "versions" / "v0002" / "snapshot.json").read_text())
        key = list(snap1.keys())[0]
        assert snap1[key] != snap2[key]

    def test_regression_version_count_consistente(self, repo_dir):
        """RT-02: version_count en metadata debe ser consistente con el número de commits."""
        repo.init_repository(".")
        f = _create_file("f.py", "v1\n")
        repo.add_file("f.py")
        for i in range(5):
            f.write_text(f"v{i}\n")
            repo.commit(f"commit {i}")
        import json
        meta = json.loads((repo_dir / ".sbac" / "metadata.json").read_text())
        assert meta["version_count"] == 5

    def test_regression_checkout_no_borra_no_rastreados(self, repo_dir):
        """RT-03: checkout no debe eliminar archivos no rastreados."""
        repo.init_repository(".")
        f = _create_file("f.py", "v1\n")
        repo.add_file("f.py")
        repo.commit("v1")
        f.write_text("v2\n")
        repo.commit("v2")
        # Crear archivo no rastreado
        extra = _create_file("extra.txt", "no rastreado\n")
        repo.checkout("v0001")
        # El archivo extra debe seguir existiendo
        assert extra.exists()
        assert extra.read_text() == "no rastreado\n"

    def test_regression_baseline_apunta_a_version_correcta(self, repo_dir):
        """RT-04: la línea base debe apuntar exactamente a la versión indicada."""
        repo.init_repository(".")
        f = _create_file("f.py", "v1\n")
        repo.add_file("f.py")
        repo.commit("v1")
        f.write_text("v2\n")
        repo.commit("v2")
        repo.create_baseline("estable", version_id="v0001")
        bls = repo.list_baselines()
        assert bls["estable"]["version_id"] == "v0001"

    def test_regression_add_no_agrega_duplicados(self, repo_dir):
        """RT-05: add duplicado no debe agregar entradas repetidas en el índice."""
        repo.init_repository(".")
        _create_file("f.py")
        repo.add_file("f.py")
        repo.add_file("f.py")  # duplicado
        import json
        idx = json.loads((repo_dir / ".sbac" / "index.json").read_text())
        count = sum(1 for t in idx["tracked"] if "f.py" in t)
        assert count == 1


# ══════════════════════════════════════════════════════════════════════════════
# 11. PRUEBAS DE MANEJO DE ERRORES
# ══════════════════════════════════════════════════════════════════════════════

class TestManejoErrores:
    """ET: pruebas de manejo de errores y casos borde."""

    def test_error_repositoryerror_es_exception(self):
        """ET-01: RepositoryError es subclase de Exception."""
        assert issubclass(repo.RepositoryError, Exception)

    def test_commit_solo_espacios_lanza_error(self, repo_dir):
        """ET-02: mensaje de commit con solo espacios lanza RepositoryError."""
        repo.init_repository(".")
        _create_file("f.py")
        repo.add_file("f.py")
        with pytest.raises(repo.RepositoryError, match="vacío"):
            repo.commit("   ")

    def test_get_version_info_inexistente(self, repo_dir):
        """ET-03: get_version_info de versión inexistente lanza RepositoryError."""
        repo.init_repository(".")
        with pytest.raises(repo.RepositoryError, match="no encontrada"):
            repo.get_version_info("v9999")

    def test_diff_misma_version(self, repo_dir):
        """ET-04: diff entre la misma versión no genera cambios."""
        repo.init_repository(".")
        _create_file("f.py", "contenido\n")
        repo.add_file("f.py")
        repo.commit("v1")
        diffs = repo.diff_versions("v0001", "v0001")
        for lines in diffs.values():
            assert lines == []
