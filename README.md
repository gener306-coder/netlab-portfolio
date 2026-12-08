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
├── AGENTS.md                         # Constitución del proyecto: roles, ciclo y guardrails
├── CLAUDE.md -> AGENTS.md            # Enlace para Claude Code
├── .agents/                          # Reglas y skills de Google Antigravity
├── tools/
│   └── gns3_lab.py                   # Control de GNS3 (API REST v2 + Telnet, solo stdlib)
├── templates/
│   ├── plantilla-spec.md
│   └── plantilla-lab.md
├── bloque-0-infraestructura/
│   └── README.md                     # Entorno de laboratorio validado
└── bloque-1-capa2/
    ├── lab-1.1-vlans-basicas.md      # VLANs básicas y aislamiento L2 (legado)
    ├── lab-1.2-trunks/
    │   ├── spec.md                   # Contrato (legado)
    │   └── README.md                 # Trunks 802.1Q
    └── lab-1.3-stp-etherchannel/
        ├── README.md                 # STP + EtherChannel LACP y Post-Mortem de failover
        ├── topologia.json            # Topología declarativa para gns3_lab.py
        ├── configs/                  # running-config reales
        └── evidencias/               # auditoria.log, resumen_tecnico.md, .pcap
```

## Laboratorios

### Bloque 1 — Capa 2 y Switching

| Lab | Tema | Equipos | Estado |
|-----|------|---------|:------:|
| [1.1](bloque-1-capa2/lab-1.1-vlans-basicas.md) | VLANs básicas y aislamiento L2 | Cisco vIOS-L2 + 4 VPCS | ✅ Completado |
| [1.2](bloque-1-capa2/lab-1.2-trunks/README.md) | Enlaces trunk y etiquetado IEEE 802.1Q · [spec](bloque-1-capa2/lab-1.2-trunks/spec.md) | 2× Cisco vIOS-L2 + 4 VPCS | ✅ Completado |
| [1.3](bloque-1-capa2/lab-1.3-stp-etherchannel/README.md) | Rapid-PVST+ y EtherChannel LACP · Post-Mortem de failover en vIOS-L2 · Break-Fix de trunk, VLAN y root bridge | 2× Cisco vIOS-L2 + 4 VPCS | ✅ Completado |

## Stack tecnológico

- **Emulación:** GNS3 (nativo) sobre KVM/QEMU
- **Vendors:** Cisco vIOS-L2, MikroTik CHR (RouterOS v7), Linux
- **Análisis:** Wireshark
- **Automatización:** Python ([`tools/gns3_lab.py`](tools/gns3_lab.py)), Netmiko (Bloque 5)

## Metodología

Cada tema sigue el ciclo ágil definido en [`AGENTS.md`](AGENTS.md):

1. **Teoría:** briefing técnico previo.
2. **Práctica A (guiada):** la topología se despliega en GNS3 con `tools/gns3_lab.py` y la CLI se configura a mano, con verificación en Wireshark.
3. **Práctica B (reto difícil):** ticket *Break-Fix* con fallas inyectadas en secreto, que se diagnostican y reparan sin pistas.
4. **Auditoría y exportación:** auditoría en solo lectura y volcado de `configs/` y `evidencias/` reales.
5. **Portafolio:** documentación de ambos ejercicios con Post-Mortem, validada contra las evidencias.

Ningún dato del portafolio es inventado: toda salida proviene de los equipos del laboratorio.
