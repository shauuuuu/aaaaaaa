# Manual de Usuario — SBAC
## Sistema Básico de Administración de Configuración

**Versión:** 1.0.0  
**Última actualización:** 2024  

---

## Tabla de Contenidos

1. [Introducción](#1-introducción)
2. [Instalación](#2-instalación)
3. [Uso desde Línea de Comandos (CLI)](#3-uso-desde-línea-de-comandos-cli)
4. [Uso desde la Interfaz Web](#4-uso-desde-la-interfaz-web)
5. [Flujo de Trabajo Típico](#5-flujo-de-trabajo-típico)
6. [Referencia de Comandos](#6-referencia-de-comandos)
7. [Preguntas Frecuentes](#7-preguntas-frecuentes)
8. [Estructura Interna del Repositorio](#8-estructura-interna-del-repositorio)

---

## 1. Introducción

El **SBAC** (Sistema Básico de Administración de Configuración) es una herramienta Python que permite gestionar versiones de archivos de código. Funciona de forma similar a Git en sus conceptos fundamentales, pero con una implementación simple y educativa.

**Características principales:**
- Control de versiones de archivos (commits)
- Gestión de líneas base (baselines)
- Comparación entre versiones (diff)
- Restauración a versiones anteriores (checkout)
- Interfaz de línea de comandos (CLI)
- Interfaz web con Flask

---

## 2. Instalación

### Requisitos previos
- Python 3.9 o superior
- pip

### Pasos de instalación

```bash
# 1. Clonar o descomprimir el proyecto
cd sbac/

# 2. Instalar dependencias
pip install flask pytest pytest-cov

# 3. Verificar instalación
python -m sbac.cli --help
```

### Con Docker (opcional)
```bash
# Construir imagen
docker build -t sbac .

# Ejecutar contenedor
docker run -v $(pwd):/workspace -p 5000:5000 sbac
```

---

## 3. Uso desde Línea de Comandos (CLI)

Todos los comandos se ejecutan desde el directorio del proyecto con:
```bash
python -m sbac.cli <comando> [argumentos]
```

### 3.1 Inicializar un repositorio

```bash
python -m sbac.cli init
```

Crea el directorio `.sbac/` en el directorio actual con todos los archivos de metadatos necesarios.

**Ejemplo:**
```
$ python -m sbac.cli init
✔ Repositorio SBAC inicializado en '.sbac'
```

---

### 3.2 Añadir archivos al seguimiento

```bash
python -m sbac.cli add <archivo>
```

Registra un archivo para que el SBAC lo incluya en los commits.

**Ejemplo:**
```
$ python -m sbac.cli add main.py
✔ Archivo añadido al seguimiento: main.py

$ python -m sbac.cli add main.py
ℹ 'main.py' ya estaba en seguimiento.
```

**Nota:** El archivo debe existir en el sistema de archivos.

---

### 3.3 Ver estado del repositorio

```bash
python -m sbac.cli status
```

Muestra:
- Última versión guardada
- Archivos modificados desde el último commit
- Archivos rastreados pero eliminados
- Archivos en el directorio no rastreados

**Ejemplo:**
```
$ python -m sbac.cli status
Última versión: v0001

Modificados (pendientes de commit):
  M  main.py

Archivos sin rastrear:
  ?  README.md
  ?  tests/test_main.py
```

---

### 3.4 Crear una nueva versión (commit)

```bash
python -m sbac.cli commit "mensaje descriptivo" [--author "Nombre"]
```

Guarda una instantánea (snapshot) de todos los archivos rastreados.

**Ejemplo:**
```
$ python -m sbac.cli commit "Agrego función de login" --author "Angel"
✔ Commit creado: v0002 — "Agrego función de login"
```

---

### 3.5 Ver historial de versiones

```bash
python -m sbac.cli history
```

**Ejemplo:**
```
$ python -m sbac.cli history
  v0002  2024-11-15T14:30:22  [Angel]  Agrego función de login
         Archivos: main.py, utils.py
  v0001  2024-11-15T10:15:00  [usuario]  commit inicial
         Archivos: main.py
```

---

### 3.6 Crear línea base

```bash
python -m sbac.cli baseline "nombre" [--version vXXXX]
```

Marca una versión como hito importante (línea base). Si no se especifica versión, usa la última.

**Ejemplo:**
```
$ python -m sbac.cli baseline "release-1.0"
✔ Línea base 'release-1.0' creada apuntando a v0002

$ python -m sbac.cli baseline "version-estable" --version v0001
✔ Línea base 'version-estable' creada apuntando a v0001
```

---

### 3.7 Listar líneas base

```bash
python -m sbac.cli list-baselines
```

**Ejemplo:**
```
$ python -m sbac.cli list-baselines
Líneas base disponibles:
  release-1.0          → v0002  (2024-11-15T14:35:00)
  version-estable      → v0001  (2024-11-15T14:36:00)
```

---

### 3.8 Ver diferencias entre versiones

```bash
python -m sbac.cli diff <v1> <v2> [--archivo ruta/archivo.py]
```

Muestra las diferencias en formato unified diff entre dos versiones.

**Ejemplo:**
```
$ python -m sbac.cli diff v0001 v0002

--- main.py ---
--- v0001/main.py
+++ v0002/main.py
@@ -1,3 +1,6 @@
 def main():
-    print("hola")
+    print("hola mundo")
+
+def login(user, password):
+    return user == "admin"
```

Las líneas con `+` son nuevas, las líneas con `-` fueron eliminadas.

---

### 3.9 Restaurar a una versión anterior (checkout)

```bash
python -m sbac.cli checkout <version>
```

⚠️ **Advertencia:** Esta operación sobreescribe los archivos actuales con el contenido de la versión especificada.

**Ejemplo:**
```
$ python -m sbac.cli checkout v0001
✔ Restaurado a versión v0001
  ← main.py
  ← utils.py
```

---

## 4. Uso desde la Interfaz Web

### 4.1 Iniciar el servidor

```bash
python app.py
```

Luego abrir en el navegador: **http://localhost:5000**

### 4.2 Pantalla principal

La pantalla principal muestra cuatro secciones:

| Sección | Descripción |
|---------|-------------|
| **Estado del Repositorio** | Archivos modificados, faltantes y en seguimiento |
| **Añadir Archivo / Commit** | Formularios para add y commit |
| **Historial de Versiones** | Lista de commits con botones de checkout y diff |
| **Líneas Base** | Formulario para crear y lista de baselines |

### 4.3 Comparar versiones (Diff)

Usar el formulario de "Comparar Versiones" en la parte inferior de la pantalla, o ir directamente a:
```
http://localhost:5000/diff?v1=v0001&v2=v0002
```

Los cambios se muestran con colores:
- 🟢 **Verde**: líneas añadidas
- 🔴 **Rojo**: líneas eliminadas
- ⬜ **Gris**: líneas de contexto

---

## 5. Flujo de Trabajo Típico

```
1. Inicializar el repositorio
   $ python -m sbac.cli init

2. Añadir archivos a seguimiento
   $ python -m sbac.cli add mi_programa.py
   $ python -m sbac.cli add config.py

3. Hacer el primer commit
   $ python -m sbac.cli commit "versión inicial"

4. Trabajar en el código...
   (editar archivos)

5. Ver qué cambió
   $ python -m sbac.cli status

6. Guardar nueva versión
   $ python -m sbac.cli commit "implemento nueva funcionalidad"

7. Marcar versión estable como línea base
   $ python -m sbac.cli baseline "release-1.0"

8. Si algo sale mal, volver a versión anterior
   $ python -m sbac.cli checkout v0001
```

---

## 6. Referencia de Comandos

| Comando | Descripción | Uso |
|---------|-------------|-----|
| `init` | Inicializar repositorio | `sbac init` |
| `add` | Añadir archivo al seguimiento | `sbac add <archivo>` |
| `status` | Ver estado actual | `sbac status` |
| `commit` | Crear nueva versión | `sbac commit "mensaje" [--author Nombre]` |
| `history` | Ver historial | `sbac history` |
| `checkout` | Restaurar versión | `sbac checkout <vXXXX>` |
| `baseline` | Crear línea base | `sbac baseline "nombre" [--version vXXXX]` |
| `list-baselines` | Listar líneas base | `sbac list-baselines` |
| `diff` | Comparar versiones | `sbac diff <v1> <v2> [--archivo f.py]` |

---

## 7. Preguntas Frecuentes

**¿Puedo usar SBAC sin ejecutar `init` primero?**  
No. Todos los comandos requieren un repositorio inicializado. Si intentas usar otro comando sin init, recibirás el error "No se encontró repositorio SBAC".

**¿Qué pasa si elimino un archivo que estaba en seguimiento?**  
El SBAC lo reportará como "faltante" en el `status`. El archivo sigue en las versiones guardadas y puede restaurarse con `checkout`.

**¿El SBAC guarda archivos binarios (imágenes, PDFs)?**  
Sí, los copia como archivos binarios. Sin embargo, el `diff` solo es útil para archivos de texto.

**¿Puedo tener múltiples repositorios SBAC?**  
Sí, en diferentes directorios. Cada directorio con `.sbac/` es un repositorio independiente.

**¿Cómo ejecuto las pruebas del sistema?**  
```bash
python -m pytest tests/test_sbac.py -v
```

**¿El SBAC es compatible con Git?**  
No, son sistemas completamente independientes. Puedes usar ambos en el mismo directorio sin conflicto (`.sbac` es ignorado por Git si lo agregas al `.gitignore`).

---

## 8. Estructura Interna del Repositorio

Cuando inicializas un repositorio, se crea la siguiente estructura:

```
.sbac/
├── metadata.json          # Metadatos globales del repositorio
├── index.json             # Lista de archivos en seguimiento
├── baselines.json         # Líneas base definidas
└── versions/
    ├── v0001/
    │   ├── commit.json    # Metadatos del commit (mensaje, autor, fecha)
    │   ├── snapshot.json  # Hashes SHA-256 de cada archivo
    │   └── <archivos>     # Copia exacta de los archivos rastreados
    ├── v0002/
    │   └── ...
    └── ...
```

### Formato de `commit.json`
```json
{
  "id": "v0001",
  "message": "primer commit",
  "author": "Angel",
  "timestamp": "2024-11-15T10:15:00.123456",
  "files": ["main.py", "utils.py"],
  "parent": null
}
```

### Formato de `snapshot.json`
```json
{
  "main.py": "a1b2c3d4e5f6...",
  "utils.py": "f6e5d4c3b2a1..."
}
```

Los valores son hashes SHA-256 del contenido de cada archivo en el momento del commit.

---

*SBAC v1.0.0 — Proyecto Final, Pruebas de Software y Administración de la Configuración — Facultad de Ciencias, UNAM*
