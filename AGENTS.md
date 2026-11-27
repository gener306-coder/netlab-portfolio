# AGENTS.md — Documento rector del proyecto

> Este archivo define las reglas de trabajo para cualquier agente de IA (Claude Code u otros) que opere en este repositorio.
> `CLAUDE.md` es un enlace simbólico a este archivo: **toda modificación se hace aquí**.

---

## 1. Propósito del repositorio

- **Formación práctica en redes** orientada a entornos de producción y a la preparación de las certificaciones **Cisco CCNA 200-301** y **MikroTik MTCNA**.
- **Portafolio público** en GitHub: [`gener306-coder/netlab-portfolio`](https://github.com/gener306-coder/netlab-portfolio).
- Todo el contenido publicado se basa en **evidencias reales** obtenidas en el laboratorio. **Nunca datos ficticios.**

El objetivo principal es que **el estudiante aprenda haciendo**. El agente actúa como instructor, aprovisionador y auditor, no como ejecutor de las configuraciones.

---

## 2. Stack tecnológico y entorno

### Hardware y sistema operativo

| Componente | Especificación |
|------------|----------------|
| Equipo | HP EliteBook 840 G5 |
| Memoria | 8 GB RAM + 4 GB Swap (`/swapfile`) |
| Virtualización | Intel VT-x activo |
| SO | Linux Mint XFCE |

### Herramientas

| Herramienta | Uso |
|-------------|-----|
| GNS3 nativo sobre KVM/QEMU | Simulador. API local en `http://localhost:3080` |
| Wireshark | Captura y análisis de tráfico en los enlaces |
| xfce4-terminal + telnet | Consolas de los dispositivos |

### Imágenes activas

| Imagen | Plataforma | Formato | RAM | Interfaces | Notas |
|--------|------------|---------|----:|------------|-------|
| Cisco vIOS-L2 | QEMU/KVM | qcow2 | 768 MB | 8× Gi (`e1000`) | Disco IDE. Trae VLAN 100/200/300 predefinidas |
| Cisco c7200 | Dynamips | IOS 15.x | 256 MB | Según módulos | Router Cisco |
| MikroTik CHR | QEMU/KVM | Raw (`.img`) | 256 MB | 4× ether | RouterOS v7 |
| VPCS | GNS3 integrado | — | Mínima | 1 | Hosts finales de prueba |

### Presupuesto de RAM

> **Límite: ~3.5 GB de RAM asignada simultánea por topología.**

Antes de proponer una topología, el agente debe calcular la RAM asignada total y verificar que no supera el límite. Ejemplo de referencia:

| Nodos | Cálculo | Total |
|-------|---------|------:|
| 2× vIOS-L2 + 2× CHR + 2× c7200 | 2×768 + 2×256 + 2×256 | 2560 MB |

---

## 3. Metodología SDD (Spec-Driven Development)

Cada laboratorio vive en su propia carpeta dentro del bloque correspondiente:

```text
bloque-1-capa2/
└── lab-1.2-trunks/
    ├── spec.md        # Fase 1: contrato del laboratorio
    ├── README.md      # Fase 6: documentación final
    ├── configs/       # Configuraciones reales exportadas (opcional)
    └── capturas/      # Evidencias de Wireshark (opcional)
```

### Ciclo de cada laboratorio

| Fase | Nombre | Responsable | Entregable |
|:----:|--------|-------------|------------|
| 1 | **Especificación** | Agente + estudiante | `spec.md` (desde [`templates/plantilla-spec.md`](templates/plantilla-spec.md)) |
| 2 | **Aprovisionamiento** | **Estudiante** (montaje manual en GNS3) | Proyecto GNS3 con nodos desplegados y cableados según `spec.md` |
| 3 | **Implementación manual** | **Estudiante** | Equipos configurados por CLI y validados con Wireshark |
| 4 | **Auditoría** | Agente (solo lectura) | Informe de cumplimiento contra los criterios de aceptación |
| 5 | **Modo Chaos** *(opcional)* | Agente inyecta / estudiante repara | Falla diagnosticada y documentada |
| 6 | **Documentación** | Agente + estudiante | `README.md` (desde [`templates/plantilla-lab.md`](templates/plantilla-lab.md)) |

#### Fase 1 — `spec.md`
Contrato del laboratorio: objetivo, requisitos de negocio, tabla de direccionamiento IP, restricciones de seguridad, criterios de aceptación verificables y presupuesto de RAM. **No se avanza a la Fase 2 sin un `spec.md` aprobado por el estudiante.**

#### Fase 2 — Aprovisionamiento
Entorno actual: **GNS3 2.2.61 sin servidor MCP**.

- El estudiante **monta la topología manualmente** en GNS3 (proyecto, nodos y cableado) siguiendo las tablas de equipos y cableado del `spec.md`.
- El agente puede consultar la **API REST v2** en `http://localhost:3080/v2/` **solo en modo lectura** (peticiones `GET`) para verificar proyectos, nodos, enlaces o templates. Ejemplos: `GET /v2/version`, `GET /v2/projects`, `GET /v2/templates`, `GET /v2/projects/{project_id}/nodes`, `GET /v2/projects/{project_id}/links`.
- **Prohibido** usar métodos que modifiquen el estado (`POST`, `PUT`, `DELETE`) contra la API, salvo petición explícita del estudiante.
- El agente **no configura los equipos**.

#### Fase 3 — Implementación manual
El estudiante configura todos los equipos por CLI. El agente puede explicar conceptos, aclarar dudas y dar pistas graduales, **sin entregar los comandos de la solución**.

#### Fase 4 — Auditoría
El agente revisa las **salidas reales** (aportadas por el estudiante u obtenidas con comandos de solo lectura) contra cada criterio de aceptación del `spec.md`, e indica cuáles se cumplen y cuáles no, con el motivo.

#### Fase 5 — Modo Chaos / Troubleshooting *(opcional)*
A petición del estudiante, el agente inyecta **una falla controlada** en la topología **sin revelar la causa**. El estudiante diagnostica y repara. Al terminar, el agente confirma la causa raíz y se documenta en el `README.md`.

#### Fase 6 — `README.md`
Documentación final con salidas reales, diagramas Mermaid, análisis de Wireshark y lecciones aprendidas reales del estudiante.

---

## 4. Reglas estrictas de roles (guardrails)

### ❌ PROHIBIDO

- **Configurar equipos por el estudiante en los Bloques 1 al 4.** El agente no ejecuta ni entrega comandos de configuración de Cisco IOS ni de MikroTik RouterOS que resuelvan el laboratorio.
  - **Excepción 1:** Fase 5 (inyección de fallas del Modo Chaos).
  - **Excepción 2:** el estudiante pide **explícitamente** la solución tras agotar sus intentos.
- **Inventar salidas de comandos**, direcciones MAC, capturas o resultados de pruebas.
- **Publicar enlaces rotos** (imágenes, archivos o rutas inexistentes) en GitHub.
- **Inventar lecciones aprendidas.** Solo se documentan hallazgos reales del estudiante.

### ✅ PERMITIDO

- Consultar la API REST v2 de GNS3 (`http://localhost:3080/v2/`) en modo solo lectura para verificar proyectos, nodos, enlaces y templates (Fase 2).
- Redactar y refinar `spec.md` junto al estudiante (Fase 1).
- Validar criterios de aceptación con comandos de **solo lectura** (`show ...` en Cisco, `print` en MikroTik) (Fase 4).
- Generar diagramas Mermaid.
- Documentar evidencias reales aportadas por el estudiante.
- Explicar teoría, protocolos y el porqué de cada configuración.
- Desarrollar scripts de automatización **a partir del Bloque 5** (NetDevOps).

### 📋 Rigor documental

- Si falta una evidencia real, se marca como **`[PENDIENTE]`** en el documento o se solicita al estudiante. Nunca se rellena con un ejemplo.
- Las imágenes se enlazan solo cuando el archivo existe en el repositorio. Si aún no existe, el enlace se deja comentado (`<!-- ... -->`).
- Toda salida incluida en un `README.md` debe provenir del laboratorio del estudiante.

---

## 5. Roadmap

| Bloque | Tema | Contenido | Carpeta |
|:------:|------|-----------|---------|
| 0 | Infraestructura | KVM/QEMU, GNS3 nativo, Wireshark, MikroTik CHR, Cisco vIOS-L2 | `bloque-0-infraestructura/` |
| 1 | Capa 2 y Switching | Subnetting, VLANs, 802.1Q, STP, EtherChannel | `bloque-1-capa2/` |
| 2 | Capa 3 y Routing | Estático, Router-on-a-Stick, OSPF, BGP (intro) | `bloque-2-capa3/` |
| 3 | Servicios y Seguridad | DHCP, DNS, NAT/PAT, ACLs, SSH, Hardening | `bloque-3-servicios/` |
| 4 | Interoperabilidad Multi-Vendor | Cisco + MikroTik + Linux | `bloque-4-multivendor/` |
| 5 | NetDevOps y Automatización | Python/Netmiko, backups, validación | `bloque-5-netdevops/` |
| 6 | Troubleshooting y Simulacros | Resolución de fallas y simulacros de certificación | `bloque-6-troubleshooting/` |

El estado actualizado de cada bloque se mantiene en el [`README.md`](README.md) principal.

### Convención de commits

| Prefijo | Uso | Ejemplo |
|---------|-----|---------|
| `docs(bloque-X): ...` | Documentación de un bloque o actualización del roadmap | `docs(bloque-1): marca Bloque 1 en progreso` |
| `feat(lab-X.Y): ...` | Nuevo laboratorio o avance de fase (spec, README, evidencias) | `feat(lab-1.2): agrega spec.md de trunks 802.1Q` |
| `chore: ...` | Mantenimiento: plantillas, `.gitignore`, estructura, reglas del agente | `chore: agrega AGENTS.md y plantilla de spec` |

- Mensajes en español, en modo imperativo y en minúscula tras el prefijo.
- El agente **no hace commit ni push sin que el estudiante lo pida**.
