---
name: auditar-portafolio
description: >-
  Audita todo el repositorio netlab-portfolio en modo solo lectura para detectar
  enlaces rotos, discrepancias entre disco y el README.md raíz, archivos pesados o
  ignorables y laboratorios incompletos o con marcas [PENDIENTE]. Usar cuando el
  usuario invoque /auditar-portafolio o pida revisar la salud del portafolio.
---

# Skill: Auditar Portafolio (`/auditar-portafolio`)

Inspecciona la integridad documental y de repositorio de `netlab-portfolio` **estrictamente en modo solo lectura** (sin modificar, crear ni eliminar archivos, y sin hacer commits).

---

## Procedimiento de auditoría

### 1. Verificación de enlaces rotos
- Recorre todos los archivos Markdown (`*.md`) del repositorio (excluyendo `.git/` y `notas/`).
- Extrae todos los enlaces Markdown relativos (`[texto](ruta)`) e imágenes (`![alt](ruta)`), ignorando URLs externas (`http://`, `https://`) y anclas internas (`#...`).
- Resuelve cada ruta relativa respecto al archivo que la contiene y comprueba que el destino exista en disco.
- Reporta archivo origen, línea y destino faltante para cada enlace roto.

### 2. Sincronización entre disco y `README.md` raíz
- Lista los bloques (`bloque-*`) y laboratorios reales presentes en disco (tanto carpetas `lab-X.Y-*` como archivos legado tipo `lab-1.1-*.md`).
- Lee el `README.md` raíz y compara contra la realidad en disco:
  - Tabla **Progreso** (estados de Bloques 0–6 frente al avance real y a `AGENTS.md`).
  - Sección **Laboratorios** (que todos los labs reales estén enlazados y sin enlaces huérfanos).
  - Árbol **Estructura del repositorio** (que refleje los directorios y archivos clave existentes).

### 3. Control de peso y archivos ignorables / privados
- Busca archivos mayores a **1 MB** (`> 1048576` bytes) en el repositorio (excluyendo `.git/`), reportando tamaño y si están rastreados por Git (`git ls-files`).
- Verifica también archivos `.pcap` que superen los **500 KB** recomendados para evidencias.
- Revisa `git ls-files` y `git status --ignored -s` (o recorrido en disco) para detectar posibles filtraciones o intentos de seguimiento de:
  - `notas/`
  - `*.pcapng`
  - Imágenes de VMs (`*.qcow2`, `*.vmdk`, `*.img`, `*.bin`, `*.iso`, `*.vdi`, `*.ova`)
  - Temporales de GNS3 (`project-files/`, `*.gns3project`, `*.nvram`, `vlan.dat`)

### 4. Completitud de laboratorios y marcas `[PENDIENTE]`
- Busca cualquier ocurrencia de `[PENDIENTE]` (insensible a mayúsculas o exacta) en los archivos `*.md` del portafolio (excluyendo `.agents/`, `templates/` y `notas/`), indicando archivo y línea.
- Para cada carpeta `lab-X.Y-*` en `bloque-*`:
  - Comprueba si existen `README.md`, `configs/` (con al menos un `.cfg` o `.rsc`) y `evidencias/` (con `auditoria.log`, `resumen_tecnico.md` y capturas si aplica).
  - Nota: distingue explícitamente los laboratorios legado señalados en `AGENTS.md` (por ejemplo `bloque-1-capa2/lab-1.1-vlans-basicas.md` y `bloque-1-capa2/lab-1.2-trunks/spec.md`) para no reportarlos erróneamente como fallos de la nueva estructura sin aclararlo.

---

## Formato del reporte final

Entrega un informe claro y accionable en español con estas 4 secciones (indicando `✅ Sin hallazgos` cuando una categoría esté limpia):
1. **Enlaces rotos**
2. **Discrepancias con `README.md` raíz**
3. **Archivos pesados o ignorables**
4. **Laboratorios incompletos / marcas `[PENDIENTE]`**
5. **Resumen de estado y próximos pasos recomendados** (solo recomendaciones; no ejecutes cambios a menos que el usuario lo pida).
