# Plan de Pruebas — IEEE 829
## Sistema Básico de Administración de Configuración (SBAC)

---

**Documento:** Plan de Pruebas  
**Versión:** 1.0  
**Fecha:** 2024  
**Estándar:** IEEE 829-2008  
**Curso:** Pruebas de Software y Administración de la Configuración  
**Institución:** Facultad de Ciencias, UNAM  

---

## 1. Identificador del Plan de Pruebas

**ID:** SBAC-TP-001  
**Proyecto:** Sistema Básico de Administración de Configuración (SBAC)  
**Versión del software bajo prueba:** 1.0.0  

---

## 2. Introducción

### 2.1 Descripción del Sistema

El SBAC es una aplicación Python que implementa funcionalidades básicas de administración de configuración para archivos de código fuente. Ofrece control de versiones, gestión de líneas base, registro de cambios, comparación entre versiones e interfaz de línea de comandos (CLI) y web (Flask).

### 2.2 Propósito del Plan

Este plan define la estrategia, alcance, recursos, cronograma y criterios de las pruebas a aplicar sobre el SBAC para asegurar que cumple con los requisitos funcionales especificados.

### 2.3 Alcance

Las pruebas cubren:
- Módulo `sbac/repository.py`: núcleo del sistema
- Módulo `sbac/cli.py`: interfaz de línea de comandos
- Aplicación `app.py`: interfaz web Flask
- Flujos de integración completos entre componentes

Quedan **fuera** del alcance:
- Pruebas de rendimiento bajo carga masiva (>10,000 archivos)
- Pruebas de seguridad de red
- Pruebas de compatibilidad con sistemas operativos distintos a Linux/macOS/Windows con Python 3.9+

---

## 3. Elementos de Prueba

| ID | Elemento | Versión |
|----|----------|---------|
| SUT-01 | `sbac/repository.py` | 1.0.0 |
| SUT-02 | `sbac/cli.py` | 1.0.0 |
| SUT-03 | `app.py` (Flask) | 1.0.0 |
| SUT-04 | `templates/index.html` | 1.0.0 |
| SUT-05 | `templates/diff.html` | 1.0.0 |

---

## 4. Características a Probar

| ID | Característica | Prioridad |
|----|----------------|-----------|
| F-01 | Inicialización del repositorio | Alta |
| F-02 | Añadir archivos al seguimiento | Alta |
| F-03 | Verificación de estado del repositorio | Alta |
| F-04 | Creación de commits (versiones) | Alta |
| F-05 | Consulta de historial de versiones | Media |
| F-06 | Restauración (checkout) a versión anterior | Alta |
| F-07 | Creación de líneas base | Media |
| F-08 | Listado de líneas base | Baja |
| F-09 | Comparación entre versiones (diff) | Media |
| F-10 | Manejo de errores y condiciones de excepción | Alta |
| F-11 | Interfaz CLI | Media |
| F-12 | Interfaz web (Flask) | Media |

---

## 5. Características que NO se Probarán

| Característica | Justificación |
|---------------|---------------|
| Pruebas de carga / estrés | Fuera del alcance académico del proyecto |
| Autenticación multiusuario | El sistema es de un solo usuario por repositorio |
| Pruebas de seguridad de inyección | No aplica a la versión 1.0 |
| Compatibilidad con Python < 3.9 | Versión mínima requerida definida |

---

## 6. Enfoque de Pruebas

### 6.1 Estrategia General

Se aplicará un enfoque de pruebas en tres niveles:

1. **Pruebas Unitarias**: cada función de `repository.py` se prueba de forma aislada usando `pytest` con fixtures de directorios temporales (`tmp_path`). Se verifican tanto casos positivos como negativos (manejo de errores).

2. **Pruebas de Integración**: se prueban flujos completos que involucran múltiples funciones en secuencia (init → add → commit → checkout, por ejemplo).

3. **Pruebas de Regresión**: conjunto de casos que validan comportamientos críticos ante futuras modificaciones del código (hashes, contadores, integridad de datos).

### 6.2 Técnicas Aplicadas

- **Caja negra**: verificación de precondiciones, postcondiciones y comportamiento ante entradas inválidas
- **Caja blanca**: revisión de rutas de código en funciones críticas (`_hash_file`, `commit`, `diff_versions`)
- **Partición de equivalencia**: casos válidos, inválidos y borde para cada función

### 6.3 Herramientas

| Herramienta | Uso | Versión |
|-------------|-----|---------|
| pytest | Framework de pruebas | ≥7.0 |
| pytest-cov | Cobertura de código | ≥4.0 |
| difflib (stdlib) | Comparación en diffs | stdlib |
| Flask test client | Pruebas de rutas web | integrado |

---

## 7. Criterios de Paso/Fallo

### 7.1 Criterios de Entrada (para iniciar pruebas)

- Código fuente compilable sin errores de sintaxis
- Dependencias instaladas (`flask`, `pytest`)
- Entorno Python ≥ 3.9 disponible

### 7.2 Criterios de Salida (para concluir pruebas)

- **Mínimo aceptable**: ≥90% de casos de prueba aprobados
- **Objetivo**: 100% de casos aprobados
- **Cobertura de código**: ≥80% de líneas cubiertas en `repository.py`
- Cero fallos en pruebas de alta prioridad (F-01 a F-04, F-06, F-10)

### 7.3 Criterios de Suspensión

Las pruebas se suspenden si:
- Más del 30% de los casos de prueba fallan en un módulo
- Se detecta corrupción del directorio `.sbac` durante las pruebas
- El entorno de pruebas deja de ser reproducible

---

## 8. Entregables de Prueba

| Entregable | Documento |
|-----------|-----------|
| Plan de pruebas | SBAC-TP-001 (este documento) |
| Especificación de diseño de pruebas | SBAC-TDS-001 |
| Casos de prueba | SBAC-TC-001 a SBAC-TC-058 |
| Procedimientos de prueba | SBAC-PROC-001 |
| Informes de incidentes | SBAC-IR-001 a SBAC-IR-XXX |
| Informe de pruebas | SBAC-TSR-001 |

---

## 9. Tareas de Prueba

| Tarea | Responsable | Duración Estimada |
|-------|-------------|-------------------|
| Configuración del entorno | Todo el equipo | 0.5 días |
| Diseño de casos de prueba | Integrantes A y B | 2 días |
| Implementación de pruebas unitarias | Integrante A | 2 días |
| Implementación de pruebas de integración | Integrante B | 1 día |
| Ejecución de pruebas | Todo el equipo | 1 día |
| Análisis de resultados y documentación | Integrante C | 1 día |
| Revisión final | Todo el equipo | 0.5 días |

---

## 10. Necesidades de Entorno

### 10.1 Hardware

- Computadora con al menos 4 GB RAM
- 500 MB de espacio en disco para el entorno y pruebas

### 10.2 Software

- Python 3.9 o superior
- pip (gestor de paquetes)
- pytest ≥7.0
- Flask ≥2.0
- Sistema operativo: Linux, macOS o Windows 10+

### 10.3 Datos de Prueba

- Archivos `.py` de texto plano generados dinámicamente por los fixtures
- No se requieren datos externos

---

## 11. Responsabilidades

| Rol | Responsabilidad |
|-----|----------------|
| Líder de pruebas | Planificación, supervisión, informe final |
| Diseñador de pruebas | Diseño de casos y procedimientos |
| Ejecutor de pruebas | Ejecución y registro de resultados |
| Desarrollador | Corrección de defectos encontrados |

---

## 12. Cronograma

| Semana | Actividades |
|--------|-------------|
| 1 | Diseño del sistema, configuración del entorno, plan de pruebas |
| 2 | Implementación del sistema, diseño de casos de prueba, pruebas unitarias |
| 3 | Pruebas de integración, análisis de resultados, correcciones |
| 4 | Pruebas de regresión, documentación completa, preparación de presentación |

---

## 13. Riesgos y Contingencias

| Riesgo | Probabilidad | Impacto | Contingencia |
|--------|-------------|---------|-------------|
| Inconsistencia del sistema de archivos en distintos SO | Media | Alto | Usar `pathlib` para rutas; probar en Linux |
| Cambios de requisitos tardíos | Baja | Medio | Control de versiones con Git; rama de pruebas separada |
| Falta de tiempo para pruebas de la interfaz web | Media | Bajo | Priorizar pruebas de `repository.py` |
| Defectos de difícil reproducción | Baja | Alto | Semilla fija en fixtures; aislar con `tmp_path` |

---

## 14. Aprobaciones

| Nombre | Rol | Firma | Fecha |
|--------|-----|-------|-------|
| | Líder del equipo | | |
| | Profesor | | |
