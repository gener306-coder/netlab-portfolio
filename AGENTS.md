# AGENTS.md — Constitución del proyecto `netlab-portfolio`

> Reglas de trabajo para los agentes de IA que operan en este repositorio.
> `CLAUDE.md` es un enlace simbólico a este archivo: **toda modificación se hace aquí**.

---

## 1. Propósito y objetivos duales

| Objetivo | Descripción |
|----------|-------------|
| **Formación** | Práctica avanzada de redes con **Cisco IOS**, **MikroTik RouterOS** y **Linux**, orientada a entornos de producción y a las certificaciones **CCNA 200-301** y **MTCNA** |
| **Portafolio** | Portafolio técnico público en GitHub ([`gener306-coder/netlab-portfolio`](https://github.com/gener306-coder/netlab-portfolio)), respaldado **únicamente** por configuraciones reales y evidencias verificables |

El estudiante aprende haciendo. Ningún agente sustituye el trabajo de configuración ni de diagnóstico del estudiante.

---

## 2. Entorno técnico y presupuesto de hardware

### Equipo

| Componente | Especificación |
|------------|----------------|
| Equipo | HP EliteBook 840 G5 |
| Memoria | **8 GB RAM + 4 GB Swap** (`/swapfile`) |
| Virtualización | Intel VT-x activo |
| SO | Linux Mint XFCE |

### Herramientas

| Herramienta | Detalle |
|-------------|---------|
| Simulador | **GNS3 2.2.61** nativo sobre KVM/QEMU |
| API | REST v2 local en `http://localhost:3080/v2/` (sin autenticación local) |
| Análisis | Wireshark |
| Consolas | `xfce4-terminal` + Telnet |
| Automatización del laboratorio | [`tools/gns3_lab.py`](tools/gns3_lab.py) (Python 3, solo librería estándar) |

### Templates activos

| Template | Plataforma | Formato | RAM | Interfaces | Notas |
|----------|------------|---------|----:|------------|-------|
| `Cisco-IOSvL2` | QEMU | qcow2 | 768 MB | 8× Gigabit (`e1000`) | Disco IDE. Trae VLAN 100/200/300 predefinidas. **Nota conocida:** `switchport mode access` puede quedar ignorado en ciertos builds; el workaround validado (Lab 1.2) es `switchport host` |
| `c7200` | Dynamips | IOS 15.x | 256 MB | Según módulos | Router Cisco |
| `MikroTik-CHR` | QEMU | Raw (`.img`) | 256 MB | 4× Ethernet | RouterOS v7 |
| `VPCS` | GNS3 integrado | — | Mínima | 1 | Hosts finales de prueba |

### Presupuesto de RAM

> **Límite estricto: 3.5 GB (3584 MB) de RAM asignada simultánea.**

- `tools/gns3_lab.py deploy` calcula la RAM total de la topología y **aborta sin crear nada** si supera 3584 MB.
- **Antes de abrir Google Antigravity IDE**, todos los nodos de GNS3 deben estar apagados (`python3 tools/gns3_lab.py stop-all <proyecto>`).

---

## 3. División estricta de roles

### 👤 Estudiante
- Configura a mano la CLI (Cisco IOS / MikroTik RouterOS).
- Captura y analiza el tráfico en Wireshark.
- Diagnostica y repara las fallas.

### 🎓 Tutor / Arquitecto (externo)
- Explica la teoría y da el briefing técnico.
- Diseña los retos de la Práctica B.
- Evalúa los conceptos con preguntas tipo examen.

### 🤖 Claude Code — Motor de Laboratorio, Chaos Engineer, Auditor QA y Editor del Portafolio
- **Controla GNS3 2.2.61** con `tools/gns3_lab.py` (API REST v2 + Telnet).
- **Despliega** proyectos, nodos y enlaces, y pre-configura **solo** elementos repetitivos (p. ej. IPs de las VPCS).
- **Práctica B (Reto Difícil / Break-Fix):** inyecta fallas realistas y controladas por Telnet **sin revelar la causa raíz**. El registro temporal de las fallas se guarda **solo** en `notas/` (ignorada por Git).
- **Audita en solo lectura** (`show` / `print` / `ping`) y vuelca las evidencias crudas en la carpeta del lab:

| Archivo | Contenido |
|---------|-----------|
| `configs/<hostname>.cfg` | `show running-config` real (Cisco) |
| `configs/<hostname>.rsc` | `/export terse` real (MikroTik) |
| `evidencias/auditoria.log` | Salidas reales de verificación, con fecha y hora |
| `evidencias/resumen_tecnico.md` | Hechos técnicos crudos de la Práctica A, fallas inyectadas y verificaciones de la Práctica B, con la fuente de cada dato, para redactar el Post-Mortem **sin inventar nada** |

- **Produce el portafolio (Fase 5):** redacta el `README.md` de cada laboratorio y actualiza el `README.md` raíz siguiendo el estándar de [`.agents/rules/portafolio.md`](.agents/rules/portafolio.md). Analiza las capturas en solo lectura (`tshark -r`) y convierte las `.pcapng` del estudiante a `.pcap` ligero (< 500 KB) para publicarlas. Verifica la integridad y hace los commits y el push **cuando el estudiante lo pide**.

### ✍️ Google Antigravity — Editor de Portafolio (opcional)
- Alternativa a Claude Code para la Fase 5, con sus reglas y skills en `.agents/` (`/documentar-lab`, `/auditar-portafolio`).
- Útil para tareas visuales: capturas de GNS3 Web UI o Wireshark y revisión del portafolio.
- Si interviene, trabaja sobre las mismas evidencias crudas y con el mismo estándar de calidad. **Nunca** usa Telnet ni escribe en la API de GNS3.

---

## 4. Ciclo ágil por tema (5 fases)

| Fase | Nombre | Responsable | Entregable |
|:----:|--------|-------------|------------|
| 1 | **Teoría** | Tutor + estudiante | Briefing técnico previo |
| 2 | **Práctica A (Guiada)** | Claude Code despliega · estudiante configura | Topología en GNS3, CLI configurada a mano, verificación en Wireshark |
| 3 | **Práctica B (Reto Difícil)** | Claude Code inyecta · estudiante repara | Diseño avanzado o ticket *Break-Fix* con 2–3 fallas secretas resuelto sin pistas iniciales |
| 4 | **Auditoría y Exportación** | Claude Code (solo lectura) | `configs/*.cfg`, `evidencias/auditoria.log`, `evidencias/resumen_tecnico.md` y nodos apagados (`stop-all`) |
| 5 | **Producción de Portafolio** | Claude Code (por defecto) o Google Antigravity | `README.md` del lab (ambos ejercicios + Post-Mortem), `README.md` raíz, capturas, validación de integridad y publicación en GitHub |

### Flujo con `tools/gns3_lab.py`

```bash
python3 tools/gns3_lab.py list                                  # proyectos y templates
python3 tools/gns3_lab.py deploy bloque-1-capa2/lab-1.3-stp-etherchannel/topologia.json
python3 tools/gns3_lab.py start-all <proyecto>
python3 tools/gns3_lab.py status <proyecto>
python3 tools/gns3_lab.py run-readonly <proyecto> <nodo> "show spanning-tree"
python3 tools/gns3_lab.py export <proyecto> bloque-1-capa2/lab-1.3-stp-etherchannel
python3 tools/gns3_lab.py stop-all <proyecto>                   # antes de abrir Antigravity
```

---

## 5. Guardrails obligatorios para Claude Code

### ❌ PROHIBIDO
- **Escribir comandos de configuración de la solución** en routers o switches por el estudiante en los Bloques 1 al 4. Únicas excepciones:
  1. Pre-configuración de las VPCS.
  2. Inyección de fallas en la Práctica B.
  3. Solución explícita cuando el estudiante indique que agotó sus intentos.
- **Hacer `git commit` o `git push` sin que el estudiante lo pida.** Antes de publicar se muestra `git status` con un resumen de los cambios. Los commits son atómicos y siguen la convención de la sección 6.
- **Publicar un `README.md` sin validarlo:** cada hostname, interfaz, VLAN, IP y salida debe coincidir con `configs/` y `evidencias/`; no puede haber enlaces rotos; las evidencias que falten se marcan `[PENDIENTE]`.
- **Escribir lecciones aprendidas que el estudiante no haya vivido o reportado.**
- **Publicar archivos pesados o privados:** `*.pcapng`, imágenes de VMs, `notas/` o `.pcap` de más de 500 KB.
- **Inventar** salidas de comandos, MACs, IPs o resultados. Si falta una evidencia, se marca como `[PENDIENTE]` o se solicita.
- **Revelar la causa raíz** de una falla inyectada antes de que el estudiante la resuelva o se rinda explícitamente.

### 🧼 Higiene de consola Telnet
- Nunca dejar sesiones Telnet colgadas: cerrar el socket limpiamente al terminar.
- No cambiar de forma destructiva el modo del estudiante. Si la consola está en `(config)#`, usar `do show ...`. Si se entra con `enable` para leer, volver con `disable`.
- Desactivar la paginación (`terminal length 0`, o `do terminal length 0` en modo configuración).
- La auditoría usa exclusivamente `run-readonly` y `export`, que rechazan cualquier comando que no sea de lectura.

### 📁 Estructura estándar de cada lab

```text
bloque-X-<tema>/
└── lab-X.Y-<nombre>/
    ├── README.md          # Fase 5 (Claude Code o Antigravity)
    ├── topologia.json     # Topología declarativa para `deploy` (opcional)
    ├── configs/           # Fase 4
    └── evidencias/        # Fase 4 (+ .pcap ligero y capturas PNG)
        ├── auditoria.log
        └── resumen_tecnico.md
```

> Legado: el Lab 1.1 (`bloque-1-capa2/lab-1.1-vlans-basicas.md`) y el `spec.md` del Lab 1.2 son anteriores a esta estructura y se conservan tal cual.

### 🔒 Archivos privados
- `notas/`: registro de fallas inyectadas y notas personales de repaso. **Nunca se publica.**

---

## 6. Roadmap y estado actual

| Bloque | Tema | Estado |
|:------:|------|--------|
| 0 | Infraestructura (KVM/QEMU, GNS3, Wireshark, CHR, vIOS-L2) | ✅ Completado |
| 1 | Capa 2 y Switching | ✅ Completado (Labs 1.1, 1.2 y 1.3). Nota: en vIOS-L2 no se prueba el failover de miembros de EtherChannel (defecto documentado en el Lab 1.3) |
| 2 | Capa 3 y Routing | ⏳ Pendiente · **siguiente bloque** |
| 3 | Servicios y Seguridad | ⏳ Pendiente |
| 4 | Interoperabilidad Multi-Vendor | ⏳ Pendiente |
| 5 | NetDevOps y Automatización | ⏳ Pendiente |
| 6 | Troubleshooting y Simulacros | ⏳ Pendiente |

### Convención de commits semánticos

| Prefijo | Uso | Ejemplo |
|---------|-----|---------|
| `docs(bloque-X): ...` | Documentación de un bloque o del roadmap | `docs(bloque-1): marca Bloque 1 en progreso` |
| `feat(lab-X.Y): ...` | Nuevo laboratorio, evidencias o README de un lab | `feat(lab-1.3): agrega evidencias de stp` |
| `chore: ...` | Infraestructura: `AGENTS.md`, `tools/`, plantillas, `.gitignore` | `chore: agrega tools/gns3_lab.py` |

Mensajes en español, en modo imperativo y en minúscula tras el prefijo.
