# Spec — Lab 1.2: Enlaces Trunk y Etiquetado IEEE 802.1Q

| Campo | Valor |
|-------|-------|
| **Bloque** | 1 — Capa 2 y Switching |
| **Certificación relacionada** | CCNA 200-301 (2.1 — VLANs; 2.2 — Conectividad interswitch / trunks 802.1Q) |
| **Estado del spec** | Aprobado |
| **Fecha** | 2026-11-27 |

> Fase 1 del ciclo SDD. Este documento es el **contrato** del laboratorio: no se monta la topología (Fase 2) hasta que esté aprobado.

---

## 1. Contexto del cliente

- **Organización:** la empresa del Lab 1.1 creció y ahora ocupa **dos pisos**, cada uno con su propio switch: `SW-CORE-01` y `SW-ACCESO-01`.
- **Problema actual:** ambos pisos tienen usuarios de **VENTAS** (VLAN 10) y de **SISTEMAS** (VLAN 20). Con enlaces de acceso harían falta un cable por VLAN entre los pisos, lo que no escala.
- **Resultado esperado por el negocio:** los usuarios de cada departamento se comunican entre pisos usando **un único enlace troncal** entre switches, sin perder el aislamiento entre departamentos.

---

## 2. Requisitos técnicos

| ID | Requisito | Prioridad |
|----|-----------|:---------:|
| RT-01 | Existen las VLAN 10 (`VENTAS`) y 20 (`SISTEMAS`) en ambos switches | Alta |
| RT-02 | Los puertos hacia los hosts son de acceso en la VLAN indicada en la tabla de cableado | Alta |
| RT-03 | El enlace `SW-CORE-01 Gi0/1` ↔ `SW-ACCESO-01 Gi0/1` es un trunk con encapsulación IEEE 802.1Q | Alta |
| RT-04 | Los hosts de la misma VLAN se comunican entre pisos a través del trunk | Alta |
| RT-05 | Los hosts de VLAN distintas permanecen aislados (sin enrutamiento) | Alta |

### Equipos

| Hostname | Imagen | Rol |
|----------|--------|-----|
| `SW-CORE-01` | Cisco vIOS-L2 | Switch del piso 1 |
| `SW-ACCESO-01` | Cisco vIOS-L2 | Switch del piso 2 |
| `PC1` | VPCS | Host VENTAS — piso 1 |
| `PC2` | VPCS | Host VENTAS — piso 2 |
| `PC3` | VPCS | Host SISTEMAS — piso 1 |
| `PC4` | VPCS | Host SISTEMAS — piso 2 |

### Topología

```mermaid
graph LR
    subgraph P1["Piso 1"]
        PC1["PC1<br/>192.168.10.11<br/>VLAN 10"]
        PC3["PC3<br/>192.168.20.11<br/>VLAN 20"]
        SW1["SW-CORE-01<br/>Cisco vIOS-L2"]
    end

    subgraph P2["Piso 2"]
        SW2["SW-ACCESO-01<br/>Cisco vIOS-L2"]
        PC2["PC2<br/>192.168.10.12<br/>VLAN 10"]
        PC4["PC4<br/>192.168.20.12<br/>VLAN 20"]
    end

    PC1 --- |"Gi0/0 · access 10"| SW1
    PC3 --- |"Gi0/2 · access 20"| SW1
    SW1 === |"Gi0/1 ↔ Gi0/1<br/>Trunk 802.1Q · VLAN 10,20"| SW2
    SW2 --- |"Gi0/0 · access 10"| PC2
    SW2 --- |"Gi0/2 · access 20"| PC4
```

### Cableado

| Origen | Interfaz | Destino | Interfaz | Tipo de enlace |
|--------|----------|---------|----------|----------------|
| `SW-CORE-01` | Gi0/0 | `PC1` | eth0 | Acceso VLAN 10 |
| `SW-CORE-01` | Gi0/2 | `PC3` | eth0 | Acceso VLAN 20 |
| `SW-ACCESO-01` | Gi0/0 | `PC2` | eth0 | Acceso VLAN 10 |
| `SW-ACCESO-01` | Gi0/2 | `PC4` | eth0 | Acceso VLAN 20 |
| `SW-CORE-01` | Gi0/1 | `SW-ACCESO-01` | Gi0/1 | Trunk IEEE 802.1Q |

> **Desviación registrada en la implementación:** el borrador definía el trunk en `Gi1/0` ↔ `Gi1/0`. En GNS3 quedó cableado en `Gi0/1` ↔ `Gi0/1`, y el spec se actualizó para reflejarlo. En consecuencia, los puertos sin uso pasan a ser `Gi0/3` y `Gi1/0`–`Gi1/3`.

---

## 3. Tabla de Direccionamiento

| Dispositivo | Interfaz | Dirección IP | Máscara / Prefijo | Gateway | VLAN |
|-------------|----------|--------------|-------------------|---------|:----:|
| `PC1` | eth0 | 192.168.10.11 | /24 (255.255.255.0) | — | 10 |
| `PC2` | eth0 | 192.168.10.12 | /24 (255.255.255.0) | — | 10 |
| `PC3` | eth0 | 192.168.20.11 | /24 (255.255.255.0) | — | 20 |
| `PC4` | eth0 | 192.168.20.12 | /24 (255.255.255.0) | — | 20 |

> Sin gateway: el laboratorio es de Capa 2. El enrutamiento entre VLANs corresponde al Bloque 2.

### Plan de VLANs

| VLAN | Nombre | Subred | Puertos en `SW-CORE-01` | Puertos en `SW-ACCESO-01` |
|:----:|--------|--------|-------------------------|---------------------------|
| 10 | `VENTAS` | 192.168.10.0/24 | Gi0/0 + trunk Gi0/1 | Gi0/0 + trunk Gi0/1 |
| 20 | `SISTEMAS` | 192.168.20.0/24 | Gi0/2 + trunk Gi0/1 | Gi0/2 + trunk Gi0/1 |

### Inventario de puertos (por switch)

| Puerto | Uso | Estado requerido |
|--------|-----|------------------|
| Gi0/0 | Acceso VLAN 10 | Activo |
| Gi0/2 | Acceso VLAN 20 | Activo |
| Gi0/1 | Trunk 802.1Q | Activo |
| Gi0/3, Gi1/0, Gi1/1, Gi1/2, Gi1/3 | Sin uso | Deshabilitado |

---

## 4. Restricciones de seguridad

| ID | Restricción | Justificación |
|----|-------------|---------------|
| RS-01 | El trunk `Gi0/1` permite **únicamente** las VLAN 10 y 20 (pruning manual) | Evitar que VLANs no autorizadas (incluidas las 100/200/300 predefinidas en vIOS-L2) crucen entre pisos |
| RS-02 | Todos los puertos sin uso de **ambos** switches quedan apagados (`shutdown`) | Reducir la superficie de ataque frente a conexiones no autorizadas |

---

## 5. Criterios de aceptación verificables

| ID | Criterio | Equipo | Comando de verificación | Resultado esperado | Cumple |
|----|----------|--------|-------------------------|--------------------|:------:|
| CA-01a | Conectividad VLAN 10 a través del trunk | `PC1` | `ping 192.168.10.12` | Respuestas exitosas desde `PC2` | ☐ |
| CA-01b | Conectividad VLAN 20 a través del trunk | `PC3` | `ping 192.168.20.12` | Respuestas exitosas desde `PC4` | ☐ |
| CA-02 | Aislamiento inter-VLAN intacto | `PC1` | `ping 192.168.20.11` | Sin respuesta de `PC3` | ☐ |
| CA-03a | Trunk operativo y podado en el piso 1 | `SW-CORE-01` | `show interfaces trunk` | `Gi0/1` con encapsulación `802.1q`, estado `trunking` y solo VLAN `10,20` permitidas | ☐ |
| CA-03b | Trunk operativo y podado en el piso 2 | `SW-ACCESO-01` | `show interfaces trunk` | `Gi0/1` con encapsulación `802.1q`, estado `trunking` y solo VLAN `10,20` permitidas | ☐ |
| CA-04a | Puertos sin uso deshabilitados en el piso 1 | `SW-CORE-01` | `show interfaces status` | Gi0/3, Gi1/0–Gi1/3 en estado `disabled` | ☐ |
| CA-04b | Puertos sin uso deshabilitados en el piso 2 | `SW-ACCESO-01` | `show interfaces status` | Gi0/3, Gi1/0–Gi1/3 en estado `disabled` | ☐ |
| CA-05 | Etiquetado 802.1Q visible en el trunk | Wireshark (enlace `Gi0/1` ↔ `Gi0/1`) | Filtro `icmp && vlan` | Tramas ICMP con cabecera IEEE 802.1Q (TPID `0x8100`): VID `10` para PC1 ↔ PC2 y VID `20` para PC3 ↔ PC4 | ☐ |

---

## 6. Presupuesto estimado de RAM

> Límite del entorno: **~3.5 GB (3584 MB) de RAM asignada simultánea.**

| Imagen | RAM por nodo | Cantidad | Subtotal |
|--------|-------------:|:--------:|---------:|
| Cisco vIOS-L2 | 768 MB | 2 | 1536 MB |
| VPCS | Mínima | 4 | ~0 MB |
| **Total** | | | **1536 MB (1.5 GB)** |

- [x] El total está por debajo de 3584 MB.

---

## Aprobación

- [x] Spec revisado y aprobado por el estudiante → se habilita la Fase 2 (montaje manual de la topología en GNS3).
