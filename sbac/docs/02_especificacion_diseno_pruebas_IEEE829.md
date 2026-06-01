# Especificación de Diseño de Pruebas — IEEE 829
## Sistema Básico de Administración de Configuración (SBAC)

---

**Documento:** Especificación de Diseño de Pruebas  
**ID:** SBAC-TDS-001  
**Versión:** 1.0  
**Fecha:** 2024  
**Referencia:** Plan de Pruebas SBAC-TP-001  

---

## 1. Identificador

**SBAC-TDS-001** — Especificación de Diseño de Pruebas del Sistema SBAC

---

## 2. Características a Probar (referencia cruzada)

Este documento especifica el diseño de pruebas para las características identificadas en el Plan de Pruebas SBAC-TP-001, secciones F-01 a F-12.

---

## 3. Refinamiento del Enfoque

### 3.1 Diseño de Pruebas Unitarias

**Principio de aislamiento**: cada función de `repository.py` se prueba en un directorio temporal (`tmp_path` de pytest) que se crea y destruye automáticamente. Esto garantiza:
- Independencia entre casos de prueba
- Reproducibilidad total
- No contaminación del sistema de archivos real

**Técnicas aplicadas**:
- **Partición de equivalencia**: se identifican clases de equivalencia válidas e inválidas para cada parámetro
- **Valor límite**: se prueban cadenas vacías, listas vacías, y versiones inexistentes
- **Tabla de decisión**: para funciones con múltiples condiciones (ej. `commit` con/sin archivos, con/sin mensaje)

### 3.2 Diseño de Pruebas de Integración

Los flujos de integración prueban la cadena completa de operaciones. Se identifican cuatro flujos principales:

| Flujo | Secuencia | Objetivo |
|-------|-----------|----------|
| IT-01 | init→add→commit→status→history→checkout | Flujo básico completo |
| IT-02 | init→add→commit×2→baseline×2→diff | Gestión de versiones con líneas base |
| IT-03 | init→add(×3)→commit→status | Múltiples archivos en seguimiento |
| IT-04 | init→add→commit×2→checkout→commit | Reanudación desde versión anterior |

### 3.3 Diseño de Pruebas de Regresión

Las pruebas de regresión validan invariantes del sistema que no deben romperse ante modificaciones futuras:

| Invariante | Verificación |
|-----------|-------------|
| El hash SHA-256 cambia si cambia el contenido | Comparar snapshots de v0001 y v0002 |
| `version_count` en metadata es consistente | Contar commits y comparar con metadata |
| `checkout` no elimina archivos no rastreados | Crear archivo extra y verificar tras checkout |
| Una línea base apunta a la versión especificada | Verificar campo `version_id` en baselines.json |
| `add` no duplica entradas en el índice | Contar ocurrencias del archivo en `tracked` |

---

## 4. Identificación de Casos de Prueba

### 4.1 Suite UT-INIT — Inicialización

| ID Caso | Descripción | Tipo | Entrada | Resultado Esperado |
|---------|-------------|------|---------|-------------------|
| UT-INIT-01 | Crear directorio .sbac | Positivo | `init_repository(".")` | `.sbac/` existe |
| UT-INIT-02 | Crear metadata.json | Positivo | `init_repository(".")` | `metadata.json` con `created_at`, `version_count=0` |
| UT-INIT-03 | Crear index vacío | Positivo | `init_repository(".")` | `index.json` con `tracked=[]` |
| UT-INIT-04 | Crear baselines vacías | Positivo | `init_repository(".")` | `baselines.json = {}` |
| UT-INIT-05 | Doble inicialización | Negativo | `init_repository` x2 | `RepositoryError` con "Ya existe" |
| UT-INIT-06 | Init en subdirectorio | Positivo | `init_repository("sub/")` | `.sbac/` en subdirectorio |

### 4.2 Suite UT-ADD — Añadir Archivos

| ID Caso | Descripción | Tipo | Entrada | Resultado Esperado |
|---------|-------------|------|---------|-------------------|
| UT-ADD-01 | Añadir archivo existente | Positivo | `add_file("main.py")` | Retorna `True` |
| UT-ADD-02 | Actualizar índice | Positivo | `add_file("app.py")` | "app.py" en `index.json["tracked"]` |
| UT-ADD-03 | Añadir duplicado | Borde | `add_file("f.py")` x2 | Retorna `False` en segunda llamada |
| UT-ADD-04 | Archivo inexistente | Negativo | `add_file("noexiste.py")` | `RepositoryError` "no encontrado" |
| UT-ADD-05 | Sin repositorio | Negativo | `add_file("f.py")` sin init | `RepositoryError` "No se encontró repositorio" |
| UT-ADD-06 | Múltiples archivos | Positivo | `add_file` x3 | Todos retornan `True` |
| UT-ADD-07 | Archivo en subdirectorio | Positivo | `add_file("src/mod.py")` | Retorna `True` |

### 4.3 Suite UT-STATUS — Estado

| ID Caso | Descripción | Tipo | Entrada | Resultado Esperado |
|---------|-------------|------|---------|-------------------|
| UT-STATUS-01 | Sin commits, archivos añadidos | Positivo | `get_status()` post-add | `modified` contiene el archivo |
| UT-STATUS-02 | Tras commit limpio | Positivo | `get_status()` post-commit | `modified == []` |
| UT-STATUS-03 | Detectar modificación | Positivo | Modificar archivo post-commit | Archivo en `modified` |
| UT-STATUS-04 | Detectar archivo faltante | Positivo | Eliminar archivo rastreado | Archivo en `missing` |
| UT-STATUS-05 | Sin repositorio | Negativo | `get_status()` sin init | `RepositoryError` |
| UT-STATUS-06 | last_version correcto | Positivo | `get_status()` post-commit | `last_version == "v0001"` |

### 4.4 Suite UT-COMMIT — Commits

| ID Caso | Descripción | Tipo | Entrada | Resultado Esperado |
|---------|-------------|------|---------|-------------------|
| UT-COMMIT-01 | Retorna ID de versión | Positivo | `commit("msg")` | Retorna `"v0001"` |
| UT-COMMIT-02 | Incrementa versión | Positivo | `commit` x2 | Segunda retorna `"v0002"` |
| UT-COMMIT-03 | Mensaje vacío | Negativo | `commit("")` | `RepositoryError` "vacío" |
| UT-COMMIT-04 | Sin archivos rastreados | Negativo | `commit("msg")` sin add | `RepositoryError` "seguimiento" |
| UT-COMMIT-05 | Crea directorio de versión | Positivo | `commit("test")` | `.sbac/versions/v0001/` existe |
| UT-COMMIT-06 | Guarda autor | Positivo | `commit("msg", author="A")` | `commit.json["author"] == "A"` |
| UT-COMMIT-07 | Guarda snapshot | Positivo | `commit("msg")` | `snapshot.json` con 1 entrada |

### 4.5 Suite UT-HIST — Historial

| ID Caso | Descripción | Tipo | Entrada | Resultado Esperado |
|---------|-------------|------|---------|-------------------|
| UT-HIST-01 | Historial vacío | Positivo | `get_history()` sin commits | `[]` |
| UT-HIST-02 | Un commit | Positivo | `get_history()` tras 1 commit | Lista con 1 elemento |
| UT-HIST-03 | Orden descendente | Positivo | `get_history()` tras 2 commits | `[v0002, v0001]` |
| UT-HIST-04 | Sin repositorio | Negativo | `get_history()` sin init | `RepositoryError` |

### 4.6 Suite UT-CHECKOUT — Restauración

| ID Caso | Descripción | Tipo | Entrada | Resultado Esperado |
|---------|-------------|------|---------|-------------------|
| UT-CHECKOUT-01 | Restaurar contenido | Positivo | `checkout("v0001")` | Archivo con contenido de v0001 |
| UT-CHECKOUT-02 | Versión inexistente | Negativo | `checkout("v9999")` | `RepositoryError` "no encontrada" |
| UT-CHECKOUT-03 | Retorna lista de archivos | Positivo | `checkout("v0001")` | Lista de archivos restaurados |
| UT-CHECKOUT-04 | Sin repositorio | Negativo | `checkout("v0001")` sin init | `RepositoryError` |

### 4.7 Suite UT-BL — Líneas Base

| ID Caso | Descripción | Tipo | Entrada | Resultado Esperado |
|---------|-------------|------|---------|-------------------|
| UT-BL-01 | Crear baseline exitosa | Positivo | `create_baseline("v1.0")` | Retorna ID de versión |
| UT-BL-02 | Queda registrada | Positivo | `create_baseline("alpha")` | "alpha" en `list_baselines()` |
| UT-BL-03 | Nombre duplicado | Negativo | `create_baseline("v1")` x2 | `RepositoryError` "Ya existe" |
| UT-BL-04 | Sin commits previos | Negativo | `create_baseline("vacia")` | `RepositoryError` |
| UT-BL-05 | Listar vacío | Positivo | `list_baselines()` sin baseline | `{}` |
| UT-BL-06 | Versión específica | Positivo | `create_baseline("b", "v0001")` | Apunta a `v0001` |

### 4.8 Suite UT-DIFF — Comparación

| ID Caso | Descripción | Tipo | Entrada | Resultado Esperado |
|---------|-------------|------|---------|-------------------|
| UT-DIFF-01 | Detectar línea añadida | Positivo | `diff_versions("v0001","v0002")` | Diff contiene `+linea2` |
| UT-DIFF-02 | Detectar línea eliminada | Positivo | `diff_versions("v0001","v0002")` | Diff contiene `-linea2` |
| UT-DIFF-03 | Sin cambios | Borde | `diff_versions("v0001","v0002")` sin mod. | Lista vacía para el archivo |
| UT-DIFF-04 | Versión inexistente | Negativo | `diff_versions("v0001","v9999")` | `RepositoryError` |
| UT-DIFF-05 | Archivo específico | Positivo | `diff_versions(..., "f.py")` | Solo 1 archivo en resultado |

### 4.9 Suite IT — Integración

| ID Caso | Descripción |
|---------|-------------|
| IT-01 | Flujo básico completo (init→add→commit→status→history→checkout) |
| IT-02 | Flujo con baseline y diff entre versiones |
| IT-03 | Flujo con múltiples archivos |
| IT-04 | Checkout y recomit desde versión anterior |

### 4.10 Suite RT — Regresión

| ID Caso | Descripción |
|---------|-------------|
| RT-01 | Hash cambia con contenido |
| RT-02 | version_count consistente |
| RT-03 | checkout no borra no rastreados |
| RT-04 | baseline apunta a versión correcta |
| RT-05 | add no agrega duplicados |

### 4.11 Suite ET — Manejo de Errores

| ID Caso | Descripción |
|---------|-------------|
| ET-01 | RepositoryError es subclase de Exception |
| ET-02 | Mensaje con solo espacios lanza error |
| ET-03 | get_version_info de versión inexistente |
| ET-04 | Diff entre la misma versión no genera cambios |

---

## 5. Criterios de Paso/Fallo por Característica

| Característica | Criterio de Paso |
|---------------|-----------------|
| F-01 Init | Directorio `.sbac` creado con 3 archivos JSON bien formados |
| F-02 Add | Archivo en `tracked`, retorno booleano correcto, errores lanzados |
| F-03 Status | Clasificación correcta en modified/missing/untracked/tracked |
| F-04 Commit | ID incremental, directorio creado, snapshot con hashes |
| F-05 History | Lista ordenada descendente, campos completos |
| F-06 Checkout | Contenido de archivo restaurado exactamente |
| F-07 Baseline | Registro en baselines.json con version_id correcto |
| F-08 List-Baselines | Dict completo con todas las baselines |
| F-09 Diff | Líneas `+`/`-` correctas, formato unified diff |
| F-10 Errores | RepositoryError lanzado con mensaje descriptivo |

---

## 6. Necesidades de Entorno Específicas

- pytest con plugin `tmp_path` (incluido por defecto desde pytest 3.9)
- Permisos de escritura en el directorio temporal del sistema
- Python 3.9+ para compatibilidad con f-strings y `pathlib`
