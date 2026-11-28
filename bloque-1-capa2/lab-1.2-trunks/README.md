# Lab 1.2 — Enlaces Trunk y Etiquetado IEEE 802.1Q

| Campo | Valor |
|-------|-------|
| **Bloque** | 1 — Capa 2 y Switching |
| **Vendors** | Cisco IOS (vIOS-L2) + VPCS |
| **Dificultad** | Básica |
| **Certificación relacionada** | CCNA 200-301 (2.1 — VLANs; 2.2 — Conectividad interswitch / trunks 802.1Q) |
| **Fecha** | 2026-11-27 |
| **Contrato** | [`spec.md`](spec.md) (Aprobado) |

---

## 1. Objetivo

Extender las VLAN 10 (VENTAS) y 20 (SISTEMAS) a un segundo piso usando **un único enlace troncal IEEE 802.1Q** entre `SW-CORE-01` y `SW-ACCESO-01`, manteniendo el aislamiento entre VLANs y limitando el trunk a las VLANs autorizadas.

- [x] Trunk 802.1Q entre `SW-CORE-01 Gi0/1` y `SW-ACCESO-01 Gi0/1`
- [x] Pruning manual: solo VLAN 10 y 20 permitidas en el trunk
- [x] Conectividad intra-VLAN entre pisos
- [x] Aislamiento inter-VLAN intacto
- [x] Etiqueta 802.1Q verificada con Wireshark
- [x] Puertos sin uso apagados en ambos switches (RS-02) — corregido tras la primera auditoría

---

## 2. Topología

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

| Origen | Interfaz | Destino | Interfaz | Tipo de enlace |
|--------|----------|---------|----------|----------------|
| `SW-CORE-01` | Gi0/0 | `PC1` | eth0 | Acceso VLAN 10 |
| `SW-CORE-01` | Gi0/2 | `PC3` | eth0 | Acceso VLAN 20 |
| `SW-ACCESO-01` | Gi0/0 | `PC2` | eth0 | Acceso VLAN 10 |
| `SW-ACCESO-01` | Gi0/2 | `PC4` | eth0 | Acceso VLAN 20 |
| `SW-CORE-01` | Gi0/1 | `SW-ACCESO-01` | Gi0/1 | Trunk IEEE 802.1Q |

> **Desviación respecto al borrador del spec:** el trunk se planificó en `Gi1/0` ↔ `Gi1/0` y se implementó en `Gi0/1` ↔ `Gi0/1`. El [`spec.md`](spec.md) se actualizó para reflejar el cableado real.

---

## 3. Tabla de Direccionamiento IP

| Dispositivo | Interfaz | Dirección IP | Máscara | Gateway | VLAN | Puerto en SW |
|-------------|----------|--------------|---------|---------|:----:|--------------|
| PC1 | eth0 | 192.168.10.11 | 255.255.255.0 | — | 10 | `SW-CORE-01` Gi0/0 |
| PC2 | eth0 | 192.168.10.12 | 255.255.255.0 | — | 10 | `SW-ACCESO-01` Gi0/0 |
| PC3 | eth0 | 192.168.20.11 | 255.255.255.0 | — | 20 | `SW-CORE-01` Gi0/2 |
| PC4 | eth0 | 192.168.20.12 | 255.255.255.0 | — | 20 | `SW-ACCESO-01` Gi0/2 |

### Puertos por switch (ambos switches)

| Puerto | Uso | Estado |
|--------|-----|--------|
| Gi0/0 | Acceso VLAN 10 | Activo |
| Gi0/1 | Trunk 802.1Q (VLAN 10,20 · nativa 1) | Activo |
| Gi0/2 | Acceso VLAN 20 | Activo |
| Gi0/3, Gi1/0 – Gi1/3 | Sin uso | `shutdown` |

---

## 4. Configuración Clave

Extractos reales de `show running-config` (2026-11-27). La configuración de VLANs e interfaces es **idéntica en ambos switches**: solo cambia el `hostname`.

### 4.1 SW-CORE-01 — Cisco vIOS-L2

```cisco
hostname SW-CORE-01
!
vtp domain CISCO-vIOS
vtp mode transparent
!
spanning-tree mode pvst
spanning-tree extend system-id
!
vlan 10
 name VENTAS
!
vlan 20
 name SISTEMAS
!
vlan 100
 name VLAN100
!
vlan 200,300
!
interface GigabitEthernet0/0
 switchport access vlan 10
 switchport mode access
 media-type rj45
 negotiation auto
 spanning-tree portfast
!
interface GigabitEthernet0/1
 switchport trunk encapsulation dot1q
 switchport trunk allowed vlan 10,20
 switchport mode trunk
 media-type rj45
 negotiation auto
!
interface GigabitEthernet0/2
 switchport access vlan 20
 switchport mode access
 media-type rj45
 negotiation auto
 spanning-tree portfast
!
interface GigabitEthernet0/3
 shutdown
 media-type rj45
 negotiation auto
!
interface GigabitEthernet1/0
 shutdown
 media-type rj45
 negotiation auto
! (Gi1/1 – Gi1/3 iguales a Gi1/0)
```

### 4.2 SW-ACCESO-01 — Cisco vIOS-L2

```cisco
hostname SW-ACCESO-01
! Bloques vtp, spanning-tree, vlan e interface idénticos a SW-CORE-01
```

### 4.3 PC1 – PC4 — VPCS

| Equipo | `show ip` → IP/MASK | MAC |
|--------|---------------------|-----|
| PC1 | 192.168.10.11/24 | 00:50:79:66:68:00 |
| PC2 | 192.168.10.12/24 | 00:50:79:66:68:01 |
| PC3 | 192.168.20.11/24 | 00:50:79:66:68:02 |
| PC4 | 192.168.20.12/24 | 00:50:79:66:68:03 |

Gateway `0.0.0.0` en las cuatro (sin gateway, como exige el spec).

---

## 5. Pruebas de Verificación

Auditoría contra los criterios de aceptación del [`spec.md`](spec.md):

| ID | Equipo | Comando | Resultado esperado | Resultado | ✔ |
|----|--------|---------|--------------------|-----------|:-:|
| CA-01a | PC1 | `ping 192.168.10.12` | Respuesta de PC2 (VLAN 10 por el trunk) | Exitoso | ☑ |
| CA-01b | PC3 | `ping 192.168.20.12` | Respuesta de PC4 (VLAN 20 por el trunk) | Exitoso | ☑ |
| CA-02 | PC1 | `ping 192.168.20.11` | Sin respuesta de PC3 | `No gateway found` (aislamiento intacto) | ☑ |
| CA-03a | SW-CORE-01 | `show interfaces trunk` | Gi0/1 · `802.1q` · `trunking` · VLAN `10,20` | Cumple (ver salida) | ☑ |
| CA-03b | SW-ACCESO-01 | `show interfaces trunk` | Gi0/1 · `802.1q` · `trunking` · VLAN `10,20` | Cumple (ver salida) | ☑ |
| CA-04a | SW-CORE-01 | `show interfaces status` | Gi0/3, Gi1/0–Gi1/3 en `disabled` | Cumple (re-auditoría) | ☑ |
| CA-04b | SW-ACCESO-01 | `show interfaces status` | Gi0/3, Gi1/0–Gi1/3 en `disabled` | Cumple (re-auditoría) | ☑ |
| CA-05 | Wireshark | Filtro `icmp && vlan` | `802.1Q Virtual LAN` con VID 10 y VID 20 | VID 10 y VID 20 confirmados por el estudiante | ☑ |

### Salida relevante

```text
SW-CORE-01# show interfaces trunk

Port        Mode             Encapsulation  Status        Native vlan
Gi0/1       on               802.1q         trunking      1

Port        Vlans allowed on trunk
Gi0/1       10,20

Port        Vlans allowed and active in management domain
Gi0/1       10,20

Port        Vlans in spanning tree forwarding state and not pruned
Gi0/1       10,20
```

**Lectura de la salida:**

| Campo | Valor | Significado |
|-------|-------|-------------|
| `Mode` | `on` | Trunk configurado de forma estática (no negociado por DTP) |
| `Encapsulation` | `802.1q` | Etiquetado estándar IEEE |
| `Status` | `trunking` | El enlace opera como trunk |
| `Native vlan` | `1` | Tráfico sin etiquetar asociado a la VLAN 1 (valor por defecto) |
| `Vlans allowed on trunk` | `10,20` | Pruning manual aplicado: las VLAN 100/200/300 predefinidas no cruzan |
| `...active in management domain` | `10,20` | Las VLAN permitidas existen en la base de datos VLAN local |
| `...forwarding state and not pruned` | `10,20` | STP reenvía ambas VLAN por el trunk |

```text
SW-ACCESO-01> show interfaces trunk

Port        Mode             Encapsulation  Status        Native vlan
Gi0/1       on               802.1q         trunking      1

Port        Vlans allowed on trunk
Gi0/1       10,20

Port        Vlans allowed and active in management domain
Gi0/1       10,20

Port        Vlans in spanning tree forwarding state and not pruned
Gi0/1       10,20
```

#### Conectividad (CA-01 / CA-02)

```text
PC1> ping 192.168.10.12 -c 3

84 bytes from 192.168.10.12 icmp_seq=1 ttl=64 time=9.616 ms
84 bytes from 192.168.10.12 icmp_seq=2 ttl=64 time=8.898 ms
84 bytes from 192.168.10.12 icmp_seq=3 ttl=64 time=6.565 ms
```

```text
PC3> ping 192.168.20.12 -c 3

84 bytes from 192.168.20.12 icmp_seq=1 ttl=64 time=8.494 ms
84 bytes from 192.168.20.12 icmp_seq=2 ttl=64 time=16.148 ms
84 bytes from 192.168.20.12 icmp_seq=3 ttl=64 time=11.639 ms
```

```text
PC1> ping 192.168.20.11 -c 2

No gateway found
```

> VPCS no tiene gateway, así que descarta el paquete antes de enviarlo porque el destino está fuera de su subred. Aunque tuviera gateway, el tráfico no cruzaría de VLAN sin un dispositivo de Capa 3.

#### Puertos sin uso (CA-04)

**Primera auditoría (2026-11-27): no cumplía.** Gi0/3 y Gi1/0–Gi1/3 aparecían en `notconnect` (habilitados administrativamente, sin cable) en ambos switches, sin `shutdown` en la configuración.

**Re-auditoría (2026-11-27): cumple.** La salida es idéntica en ambos switches:

```text
SW-CORE-01# show interfaces status

Port      Name               Status       Vlan       Duplex  Speed Type 
Gi0/0                        connected    10           auto   auto unknown
Gi0/1                        connected    trunk        auto   auto unknown
Gi0/2                        connected    20           auto   auto unknown
Gi0/3                        disabled     1            auto   auto unknown
Gi1/0                        disabled     1            auto   auto unknown
Gi1/1                        disabled     1            auto   auto unknown
Gi1/2                        disabled     1            auto   auto unknown
Gi1/3                        disabled     1            auto   auto unknown
```

`shutdown` está presente en Gi0/3 y Gi1/0–Gi1/3 tanto en el `running-config` como en el `startup-config` de ambos switches, así que la configuración está guardada.

#### Mejora fuera del spec: modo de acceso fijo

**Primeras auditorías:** Gi0/0 y Gi0/2 de ambos switches estaban en `Administrative Mode: dynamic desirable`. Funcionaban como acceso porque la VPCS no negocia DTP, pero si se conectara otro switch podían formar un trunk.

**Re-auditoría (2026-11-27): corregido.** La salida es idéntica en Gi0/0 y Gi0/2 de ambos switches:

```text
SW-CORE-01# show interfaces GigabitEthernet0/0 switchport
Name: Gi0/0
Administrative Mode: static access
Operational Mode: static access
Negotiation of Trunking: Off
```

`switchport mode access` está presente en Gi0/0 y Gi0/2 en el `running-config` y en el `startup-config` de ambos switches. La conectividad intra-VLAN (PC1 → PC2, PC3 → PC4) siguió funcionando después del cambio.

**Cómo se aplicó:** `switchport mode access` por sí solo no llegó a aplicarse. El cambio se logró con la macro `switchport host`, que en el `running-config` se expande en `switchport mode access` + `spanning-tree portfast` (y saca el puerto de cualquier EtherChannel). Por eso los puertos de acceso también tienen PortFast:

```text
SW-CORE-01# show spanning-tree interface GigabitEthernet0/0 portfast
VLAN0010            enabled
```

> PortFast es correcto aquí porque Gi0/0 y Gi0/2 conectan hosts finales (VPCS). No debe aplicarse en puertos hacia otros switches.

---

## 6. Capturas / Análisis (Wireshark)

| Enlace capturado | Filtro aplicado | Qué se observa |
|------------------|-----------------|----------------|
| `SW-CORE-01 Gi0/1` ↔ `SW-ACCESO-01 Gi0/1` | `icmp && vlan` | Tramas ICMP de PC1 ↔ PC2 con el encabezado `802.1Q Virtual LAN`, `ID: 10` |
| `SW-CORE-01 Gi0/1` ↔ `SW-ACCESO-01 Gi0/1` | `icmp && vlan` | Tramas ICMP de PC3 → PC4 con el encabezado `802.1Q Virtual LAN`, `ID: 20` |

**Análisis:**
En el enlace trunk, Wireshark muestra en el desglose de Capa 2 un encabezado adicional `802.1Q Virtual LAN` entre la cabecera Ethernet y la cabecera IP. Esa etiqueta de 4 bytes transporta el VLAN ID (`ID: 10` para el tráfico de VENTAS), que es lo que permite al switch del otro piso entregar la trama únicamente en los puertos de la VLAN correcta. En los puertos de acceso la etiqueta no aparece: el switch la retira antes de entregar la trama al host.

<!-- Pendiente: agregar la captura de Wireshark
![Etiqueta 802.1Q en el trunk](capturas/lab-1.2-trunk-vlan10.png)
-->

---

## 7. Lecciones Aprendidas

- **Lectura del desglose OSI en Wireshark:** la etiqueta `802.1Q Virtual LAN` de 4 bytes solo aparece en las tramas capturadas en el enlace trunk. En los puertos de acceso está ausente.
- **Sincronización documental:** el trunk se implementó en `Gi0/1` en lugar de `Gi1/0`. La desviación se registró tanto en el `spec.md` como en este README, para que el contrato y la evidencia coincidan.
- **Conceptos clave reforzados para la certificación:**
  - **`Vlans allowed on trunk` frente a `Vlans allowed and active in management domain`:** la primera lista refleja lo permitido en el trunk. La segunda solo incluye las VLAN que además están creadas en la base de datos VLAN local del switch.
  - **Riesgo de *Native VLAN mismatch*:** la VLAN nativa no se negocia automáticamente entre los extremos del trunk. Una discrepancia genera alertas de CDP/STP.
  - **VLAN nativa 1 por defecto:** se mantiene en este lab de forma consciente como deuda de seguridad, que se resolverá en el Bloque 3.

---

## Referencias

- [`spec.md`](spec.md) — contrato del laboratorio
- [Lab 1.1 — VLANs básicas](../lab-1.1-vlans-basicas.md)
- [IEEE 802.1Q — Bridges and Bridged Networks](https://standards.ieee.org/ieee/802.1Q/10323/)
