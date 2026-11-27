# Portafolio de Laboratorios de Redes (Multi-Vendor)

Laboratorios prácticos de redes construidos con **Cisco IOS**, **MikroTik RouterOS** y **Linux**, orientados a escenarios de entornos de producción y a la preparación de las certificaciones **CCNA** y **MTCNA**.

Cada laboratorio incluye topología, plan de direccionamiento, configuraciones por equipo, pruebas de verificación y análisis de tráfico con Wireshark.

---

## Progreso

| Bloque | Tema | Contenido | Estado |
|:------:|------|-----------|:------:|
| 0 | [Infraestructura](bloque-0-infraestructura/README.md) | KVM/QEMU, GNS3 nativo, Wireshark, MikroTik CHR, Cisco vIOS-L2 | ✅ Completado |
| 1 | Capa 2 y Switching | Subnetting, VLANs, 802.1Q, STP, EtherChannel | 🔄 En progreso |
| 2 | Capa 3 y Routing | Estático, Router-on-a-Stick, OSPF, BGP (intro) | ⏳ Pendiente |
| 3 | Servicios y Seguridad | DHCP, DNS, NAT/PAT, ACLs, SSH, Hardening | ⏳ Pendiente |
| 4 | Interoperabilidad Multi-Vendor | Cisco + MikroTik + Linux | ⏳ Pendiente |
| 5 | NetDevOps y Automatización | Python/Netmiko, backups, validación | ⏳ Pendiente |
| 6 | Troubleshooting y Simulacros | Resolución de fallas y simulacros de certificación | ⏳ Pendiente |

---

## Estructura del repositorio

```text
.
├── README.md
├── AGENTS.md                     # Reglas del proyecto y metodología SDD
├── CLAUDE.md -> AGENTS.md        # Enlace para Claude Code
├── templates/
│   ├── plantilla-spec.md         # Fase 1: contrato del laboratorio
│   └── plantilla-lab.md          # Fase 6: documentación final
├── bloque-0-infraestructura/
│   └── README.md                 # Entorno de laboratorio validado
└── bloque-1-capa2/
    ├── lab-1.1-vlans-basicas.md  # VLANs básicas y aislamiento L2
    └── lab-1.2-trunks/
        ├── spec.md               # Contrato (aprobado)
        └── README.md             # Trunks 802.1Q
```

## Laboratorios

### Bloque 1 — Capa 2 y Switching

| Lab | Tema | Equipos | Estado |
|-----|------|---------|:------:|
| [1.1](bloque-1-capa2/lab-1.1-vlans-basicas.md) | VLANs básicas y aislamiento L2 | Cisco vIOS-L2 + 4 VPCS | ✅ Completado |
| [1.2](bloque-1-capa2/lab-1.2-trunks/README.md) | Enlaces trunk y etiquetado IEEE 802.1Q · [spec](bloque-1-capa2/lab-1.2-trunks/spec.md) | 2× Cisco vIOS-L2 + 4 VPCS | ✅ Completado |

## Stack tecnológico

- **Emulación:** GNS3 (nativo) sobre KVM/QEMU
- **Vendors:** Cisco vIOS-L2, MikroTik CHR (RouterOS v7), Linux
- **Análisis:** Wireshark
- **Automatización:** Python, Netmiko

## Metodología

Los laboratorios siguen el ciclo **SDD (Spec-Driven Development)** definido en [`AGENTS.md`](AGENTS.md):

1. **Spec** ([plantilla](templates/plantilla-spec.md)): contrato con requisitos, direccionamiento, restricciones y criterios de aceptación.
2. **Montaje e implementación manual** en GNS3 por CLI.
3. **Auditoría** de salidas reales contra los criterios de aceptación.
4. **Documentación final** ([plantilla](templates/plantilla-lab.md)): Objetivo → Topología → Direccionamiento → Configuración → Verificación → Análisis → Lecciones aprendidas.
