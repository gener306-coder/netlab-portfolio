---
name: documentar-lab
description: >-
  Documenta un laboratorio de GNS3 en el portafolio a partir de sus evidencias crudas
  (configs, auditoria.log, resumen_tecnico.md, capturas y .pcap), genera o actualiza
  su README.md, sincroniza el README.md raíz y prepara la propuesta de commit.
  Usar cuando el usuario invoque /documentar-lab <ruta_del_lab> o pida redactar
  la documentación de portafolio de un laboratorio.
---

# Skill: Documentar Laboratorio (`/documentar-lab`)

Procedimiento obligatorio para transformar las evidencias exportadas por Claude Code y las capturas del estudiante en un `README.md` de portafolio verídico, verificable y listo para publicar.

> **Restricción previa:** Cumple en todo momento `.agents/rules/portafolio.md` y `AGENTS.md`. No abras sesiones Telnet ni realices escrituras contra la API de GNS3; no inventes datos técnicos.

---

## Paso 1 — Lectura e inventario de evidencias

1. Verifica que `<ruta_del_lab>` exista y lista su contenido.
2. Inspecciona todos los insumos disponibles:
   - `<ruta_del_lab>/configs/` (`*.cfg`, `*.rsc`, etc.)
   - `<ruta_del_lab>/evidencias/auditoria.log`
   - `<ruta_del_lab>/evidencias/resumen_tecnico.md`
   - `<ruta_del_lab>/topologia.json` (si existe, para cruzar nodos, plantillas, RAM y enlaces)
   - `<ruta_del_lab>/evidencias/*.png` y `<ruta_del_lab>/evidencias/*.pcap` (y verifica si existen `*.pcapng` u otros archivos indebidos)
   - `<ruta_del_lab>/README.md` (si ya existe una versión previa)
3. **Detección de vacíos antes de redactar:**
   - Si falta `evidencias/topologia.png`, recuérdale al estudiante exportarla desde GNS3 con *File > Save screenshot* (o pegarla por `Ctrl + V` si desea análisis visual).
   - Si faltan las lecciones aprendidas reales del estudiante, capturas de Wireshark o algún detalle del Post-Mortem de la Práctica B que no figure en `evidencias/resumen_tecnico.md`, **detente y hazle 2 o 3 preguntas concretas** antes de redactar el documento final.

---

## Paso 2 — Extracción de evidencia de red (`.pcap`)

1. Para cada archivo `.pcap` encontrado en `<ruta_del_lab>/evidencias/`:
   - Verifica su tamaño en disco: debe pesar **menos de 500 KB** (`< 512000` bytes). Si supera ese límite o es `.pcapng`, adviértelo al estudiante para que lo recorte o no lo incluya en Git.
   - Si `tshark` está instalado en el sistema (`command -v tshark`), ejecútalo **en modo estrictamente de solo lectura** (`tshark -r <archivo.pcap> ...`), por ejemplo:
     - Resumen general: `tshark -r <archivo.pcap> -c 50`
     - Campos específicos de protocolo (ej. `-Y "stp"`, `-Y "vlan"`, `-V -c 5`) según el tema del laboratorio.
   - Extrae únicamente los encabezados, contadores y detalles observables que respalden la sección **Análisis de tráfico** del `README.md`.
2. Si `tshark` no está instalado o no hay `.pcap`, indícalo explícitamente sin inventar paquetes ni campos.

---

## Paso 3 — Redacción y verificación cruzada

Redacta o actualiza `<ruta_del_lab>/README.md` siguiendo **todas** las secciones exigidas en `.agents/rules/portafolio.md`:

1. **Cabecera y tabla de metadatos** (Bloque, Lab, Estado, Fecha real, Equipos/Imágenes, Presupuesto RAM, Enlace a configuraciones).
2. **Objetivo y contexto empresarial**.
3. **Topología**:
   - Inserta `![Topología](evidencias/topologia.png)` **solo si `evidencias/topologia.png` existe en disco**.
   - Crea un diagrama **Mermaid** limpio y 100% sincronizado con `configs/` y `topologia.json`.
4. **Tabla de direccionamiento, VLANs y cableado real**.
5. **Práctica A — Implementación Guiada** (arquitectura, bloques clave reales comentados y enlaces relativos directos a `configs/<archivo>`).
6. **Práctica B — Reto Difícil / Análisis Post-Mortem** (**Ticket / Síntoma inicial → Metodología de diagnóstico → Causa raíz → Solución aplicada → Prevención en producción**), fiel a `evidencias/resumen_tecnico.md` y a las respuestas del estudiante.
7. **Verificación y Auditoría** (checklist + extractos reales de `evidencias/auditoria.log`).
8. **Análisis de tráfico (Wireshark / `.pcap`)** (filtros usados, PNG existentes en `evidencias/`, enlace al `.pcap` ligero si existe y explicación técnica basada en `tshark -r`).
9. **Lecciones aprendidas reales** (solo hechos, errores, bugs de plataforma y hallazgos reales del estudiante).

**Reglas de validación cruzada:**
- Comprueba manualmente que cada hostname, puerto/interfaz, VLAN, máscara e IP en el texto, tablas y Mermaid coincida exactamente con `configs/` y `evidencias/auditoria.log`.
- Cualquier dato ausente debe quedar marcado como `[PENDIENTE]` (nunca inventado).

---

## Paso 4 — Sincronización y control de calidad

1. Actualiza el `README.md` raíz del repositorio:
   - Tabla de **Progreso** (Bloques 0–6).
   - Sección **Laboratorios** con el enlace al nuevo/actualizado `README.md`.
   - Árbol **Estructura del repositorio** sincronizado con los archivos reales en disco.
2. Verifica la integridad documental:
   - Todos los enlaces Markdown relativos e imágenes en `<ruta_del_lab>/README.md` y en el `README.md` raíz apuntan a archivos existentes en disco.
   - No hay referencias ni archivos rastreados de `notas/`, `*.pcapng`, imágenes de VMs o artefactos temporales de GNS3.

---

## Paso 5 — Propuesta de cierre en Git

1. Ejecuta en solo lectura:
   - `git status`
   - `git diff --stat`
2. Presenta al estudiante:
   - La salida de `git status` y `git diff --stat`.
   - Un resumen breve de `<ruta_del_lab>/README.md` y de los cambios en `README.md` raíz (indicando si quedó alguna marca `[PENDIENTE]`).
   - Los mensajes de commit semánticos sugeridos (por ejemplo, `feat(lab-X.Y): documenta <tema> y evidencias` / `docs(bloque-X): actualiza progreso en README raíz`).
3. **Detente aquí y espera la aprobación explícita del estudiante** antes de ejecutar `git commit` o `git push`.
