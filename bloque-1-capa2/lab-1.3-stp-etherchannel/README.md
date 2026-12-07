# Lab 1.3 — STP (Rapid-PVST+) y EtherChannel LACP

| Campo | Valor |
|-------|-------|
| **Bloque** | 1 — Capa 2 y Switching |
| **Lab** | 1.3 |
| **Estado** | 🔄 En progreso: Práctica A completada con incidente documentado · Práctica B pendiente |
| **Fecha** | 2026-12-07 |
| **Equipos** | 2× Cisco vIOS-L2 (IOS 15.0) + 4× VPCS |
| **Presupuesto de RAM** | 2 × 768 MB = **1536 MB** (límite del entorno: 3584 MB) |
| **Configuraciones completas** | [`SW-CORE-01.cfg`](configs/SW-CORE-01.cfg) · [`SW-ACCESO-01.cfg`](configs/SW-ACCESO-01.cfg) |
| **Topología declarativa** | [`topologia.json`](topologia.json) (desplegada con `tools/gns3_lab.py deploy`) |

---

## 1. Objetivo y contexto

La empresa de los labs anteriores tiene sus dos pisos unidos por un único trunk (Lab 1.2). Ese enlace es un **punto único de falla**. Se añade un segundo enlace físico entre `SW-CORE-01` y `SW-ACCESO-01` y se presentan los dos como un único enlace lógico con **EtherChannel LACP**. El objetivo es duplicar el ancho de banda y tener redundancia, sin que STP bloquee ninguno de los dos.

Competencias validadas:
- Elección determinista del root bridge con Rapid-PVST+.
- Agregación de enlaces con LACP (IEEE 802.3ad) y trunk 802.1Q sobre el Port-channel.
- Prueba de failover de un miembro del bundle y diagnóstico de fallos del plano de datos con Wireshark.

---

## 2. Topología

> Captura visual de GNS3 pendiente (`evidencias/topologia.png`).

```mermaid
graph LR
    subgraph P1["Piso 1"]
        PC1["PC1<br/>192.168.10.11<br/>VLAN 10"]
        PC3["PC3<br/>192.168.20.11<br/>VLAN 20"]
        SW1["SW-CORE-01<br/>vIOS-L2<br/>Root VLAN 10/20"]
    end

    subgraph P2["Piso 2"]
        SW2["SW-ACCESO-01<br/>vIOS-L2"]
        PC2["PC2<br/>192.168.10.12<br/>VLAN 10"]
        PC4["PC4<br/>192.168.20.12<br/>VLAN 20"]
    end

    PC1 --- |"Gi0/0 · VLAN 10"| SW1
    PC3 --- |"Gi0/2 · VLAN 20"| SW1
    SW1 === |"Gi0/1 ↔ Gi0/1"| SW2
    SW1 === |"Gi0/3 ↔ Gi0/3"| SW2
    SW2 --- |"Gi0/0 · VLAN 10"| PC2
    SW2 --- |"Gi0/2 · VLAN 20"| PC4

    PO["Port-channel1 · LACP active/active<br/>Trunk 802.1Q · VLAN 10,20"] -.- SW1
    PO -.- SW2
```

---

## 3. Direccionamiento, VLANs y cableado

### Cableado

| Origen | Interfaz IOS | Adaptador GNS3 | Destino | Interfaz | Rol |
|--------|--------------|:--------------:|---------|----------|-----|
| SW-CORE-01 | Gi0/0 | e0 | PC1 | eth0 | Acceso VLAN 10 |
| SW-CORE-01 | Gi0/2 | e2 | PC3 | eth0 | Acceso VLAN 20 |
| SW-ACCESO-01 | Gi0/0 | e0 | PC2 | eth0 | Acceso VLAN 10 |
| SW-ACCESO-01 | Gi0/2 | e2 | PC4 | eth0 | Acceso VLAN 20 |
| SW-CORE-01 | Gi0/1 | e1 | SW-ACCESO-01 | Gi0/1 | Miembro de Po1 |
| SW-CORE-01 | Gi0/3 | e3 | SW-ACCESO-01 | Gi0/3 | Miembro de Po1 |

> GNS3 muestra los puertos del template vIOS-L2 como `e0`…`e7`, pero IOS los llama `Gi0/0`–`Gi0/3` y `Gi1/0`–`Gi1/3`. Los enlaces entre switches se confirmaron con CDP (`Gig 0/1 ↔ Gig 0/1`, `Gig 0/3 ↔ Gig 0/3`).

### Hosts

| Host | IP / Máscara | Gateway | MAC | VLAN |
|------|--------------|---------|-----|:----:|
| PC1 | 192.168.10.11/24 | — | 00:50:79:66:68:00 | 10 |
| PC2 | 192.168.10.12/24 | — | 00:50:79:66:68:02 | 10 |
| PC3 | 192.168.20.11/24 | — | 00:50:79:66:68:01 | 20 |
| PC4 | 192.168.20.12/24 | — | 00:50:79:66:68:03 | 20 |

### VLANs

| VLAN | Nombre | Subred | Acceso | Transporte entre pisos |
|:----:|--------|--------|--------|------------------------|
| 10 | `VENTAS` | 192.168.10.0/24 | Gi0/0 (ambos switches) | Po1 |
| 20 | `SISTEMAS` | 192.168.20.0/24 | Gi0/2 (ambos switches) | Po1 |

---

## 4. Práctica A — Implementación guiada

Topología desplegada con [`tools/gns3_lab.py`](../../tools/gns3_lab.py) a partir de [`topologia.json`](topologia.json). Los switches se configuraron a mano por CLI.

### 4.1 Spanning Tree: root bridge determinista

```cisco
! SW-CORE-01
spanning-tree mode rapid-pvst
spanning-tree vlan 10,20 priority 24576   ! root de VLAN 10 y 20
```
`SW-ACCESO-01` usa Rapid-PVST+ con la prioridad por defecto (32768), así que la elección del root no depende de la MAC.

### 4.2 EtherChannel LACP con trunk 802.1Q

```cisco
! SW-CORE-01 (SW-ACCESO-01 es idéntico, salvo el shutdown de Gi0/3)
interface Port-channel1
 switchport
 switchport trunk encapsulation dot1q
 switchport trunk allowed vlan 10,20
 switchport mode trunk
!
interface GigabitEthernet0/1
 switchport trunk encapsulation dot1q
 switchport trunk allowed vlan 10,20
 switchport mode trunk
 channel-group 1 mode active              ! LACP activo
!
interface GigabitEthernet0/3
 switchport trunk encapsulation dot1q
 switchport trunk allowed vlan 10,20
 switchport mode trunk
 shutdown                                 ! estado de la prueba de failover (sección 5)
 channel-group 1 mode active
```

- **LACP `active`/`active`:** los dos extremos negocian el bundle.
- **Configuración igual en Po1 y en los miembros:** una diferencia en encapsulación o VLANs permitidas suspendería el miembro.

### 4.3 Puertos de acceso y hardening

```cisco
interface GigabitEthernet0/0
 switchport access vlan 10
 spanning-tree portfast
!
interface GigabitEthernet0/2
 switchport access vlan 20
 spanning-tree portfast
!
interface GigabitEthernet1/1
 shutdown                                 ! igual en Gi1/0, Gi1/2 y Gi1/3 de ambos switches
```

---

## 5. Post-Mortem: incidente en la prueba de failover

> Incidente real ocurrido durante la Práctica A. Datos completos en [`evidencias/resumen_tecnico.md`](evidencias/resumen_tecnico.md) y [`evidencias/auditoria.log`](evidencias/auditoria.log).

### Ticket / Síntoma inicial
Con Po1 operativo (Gi0/1 y Gi0/3 en `(P)`), el ping PC1 → PC2 funcionaba. Para probar la persistencia se apagó Gi0/3 en `SW-CORE-01`. El puerto pasó a `(D)`, como se esperaba, pero **el ping pasó a timeout y nunca se recuperó**, aunque Po1 seguía `(SU)` con Gi0/1 agregado.

### Metodología de diagnóstico

1. **Estado del bundle:** correcto en el plano de control.
   ```
   SW-CORE-01   1      Po1(SU)         LACP      Gi0/1(P)    Gi0/3(D)
   SW-ACCESO-01 1      Po1(SU)         LACP      Gi0/1(P)    Gi0/3(s)
   ```
2. **Estado del enlace en el extremo remoto:** GNS3 no propaga la caída.
   ```
   SW-CORE-01   GigabitEthernet0/3 is administratively down, line protocol is down (disabled)
   SW-ACCESO-01 GigabitEthernet0/3 is up, line protocol is up (connected)
   ```
   SW-ACCESO-01 solo detecta la pérdida cuando vence el timeout de LACP (tasa lenta, *Long Timeout*) y suspende el puerto `(s)`.
3. **Tabla MAC antes del reinicio:** las MAC seguían apuntando al miembro caído.
   ```
   SW-CORE-01#    10    0050.7966.6802    DYNAMIC     Gi0/3    ← Gi0/3 en shutdown
   SW-ACCESO-01#  10    0050.7966.6800    DYNAMIC     Gi0/3    ← Gi0/3 suspendido
   ```
4. **Rebote de Port-channel1:** restauraba el tráfico, pero devolvía **los dos** miembros a `(P)`. En IOS, el `no shutdown` aplicado al Port-channel se propaga a todos sus miembros y reactiva el puerto apagado, así que la prueba quedaba anulada.
5. **Rebote solo del miembro superviviente (Gi0/1):** Gi0/1 volvió a agregarse solo y Gi0/3 conservó su `shutdown`, pero el tráfico siguió caído.
6. **Wireshark en los dos enlaces:** **todo el tráfico de prueba salía por Gi0/3** y no pasaba por Gi0/1, aun con Gi0/3 apagado.
7. **Guardar y reiniciar con Gi0/3 apagado:** mismo resultado.
8. **Tras el reinicio, el ARP cruza pero el unicast no:**
   ```
   SW-CORE-01#   20    0050.7966.6803    DYNAMIC     Gi0/1
   SW-ACCESO-01# 20    0050.7966.6801    DYNAMIC     Gi0/1
   PC3> ping 192.168.20.12 -c 3   →  192.168.20.12 icmp_seq=1..3 timeout
   ```
   Cada switch aprende la MAC remota por Gi0/1, así que los broadcasts ARP sí cruzan. En VPCS, `timeout` (y no `not reachable`) significa que el ARP se resolvió y lo que falla es el ICMP unicast.

### Causa raíz
- **La configuración es correcta y coherente en ambos switches:** STP, LACP y trunk coinciden, y ninguna línea del `running-config` explica la pérdida.
- **Causa:** un **defecto del plano de datos de vIOS-L2 en EtherChannel**. El reenvío unicast queda asociado al miembro Gi0/3 y no conmuta al miembro superviviente, aunque LACP marque Gi0/1 como `Collecting/Distributing`.
- **Agravante:** GNS3 no propaga la pérdida de enlace entre nodos QEMU, así que el extremo remoto tarda hasta el *Long Timeout* de LACP en enterarse.

> Evidencia descartada: `show etherchannel 1 port-channel` muestra `Load 00` y Po1 `0 packets output` incluso en un bundle recién formado. vIOS-L2 no implementa esos contadores y no sirven como prueba.

### Solución aplicada
No existe un workaround en vIOS-L2 que mantenga el miembro apagado y restaure el tráfico. El rebote de Port-channel1 recupera la conectividad solo porque reactiva todos los miembros. La validación del failover de EtherChannel queda **fuera del alcance de esta plataforma emulada**.

### Prevención en producción
- **Validar el plano de datos, no solo el de control:** `show etherchannel summary` mostraba estados correctos mientras el tráfico se perdía. Las pruebas de failover deben incluir ping continuo y captura de tráfico.
- **No usar `shutdown`/`no shutdown` en el Port-channel para aislar un miembro:** se propaga a todos los miembros.
- **Conocer los límites del laboratorio:** en GNS3 la caída de enlace no se propaga, y vIOS-L2 no reproduce fielmente el failover de EtherChannel. Las pruebas de convergencia deben confirmarse en hardware real o en una plataforma que lo soporte.

---

## 6. Verificación y auditoría

Salidas de [`evidencias/auditoria.log`](evidencias/auditoria.log) (2026-12-07, estado de la prueba de failover: Gi0/3 de SW-CORE-01 en `shutdown`).

| Verificación | Resultado |
|--------------|-----------|
| SW-CORE-01 es root de VLAN 10 y 20 | ✅ `Root bridge for: VLAN0010, VLAN0020` |
| Sin puertos bloqueados por STP (bundle visto como un único enlace) | ✅ 0 Blocking / 2 Forwarding por VLAN en ambos switches |
| Po1 como trunk 802.1Q con VLAN 10,20 | ✅ `Po1 on 802.1q trunking`, permitidas y en forwarding `10,20` |
| Po1 negociado por LACP | ✅ `Po1(SU) LACP` en ambos switches |
| Puertos sin uso apagados | ✅ Gi1/0–Gi1/3 `disabled` en ambos switches |
| Conectividad con ambos miembros activos | ✅ PC1 → PC2 operativo (línea base). **[PENDIENTE]** salida capturada |
| Conectividad con un solo miembro (failover) | ❌ Timeout. Defecto de vIOS-L2 (sección 5) |

```text
SW-CORE-01# show spanning-tree summary
Switch is in rapid-pvst mode
Root bridge for: VLAN0010, VLAN0020
...
Name                   Blocking Listening Learning Forwarding STP Active
---------------------- -------- --------- -------- ---------- ----------
VLAN0010                     0         0        0          2          2
VLAN0020                     0         0        0          2          2
```

```text
SW-ACCESO-01# show spanning-tree
VLAN0010
  Root ID    Priority    24586
             Address     0c9d.4ef2.0000
             Cost        4
             Port        65 (Port-channel1)
...
Interface           Role Sts Cost      Prio.Nbr Type
------------------- ---- --- --------- -------- --------------------------------
Gi0/0               Desg FWD 4         128.1    Shr Edge 
Po1                 Root FWD 4         128.65   Shr 
```

```text
SW-CORE-01# show interfaces trunk
Port        Mode             Encapsulation  Status        Native vlan
Po1         on               802.1q         trunking      1

Port        Vlans allowed on trunk
Po1         10,20
```

---

## 7. Análisis de tráfico (Wireshark)

Captura: [`evidencias/captura-trunk-gi0-1.pcap`](evidencias/captura-trunk-gi0-1.pcap) (9 KB, 100 frames, 70 s), tomada en el enlace **Gi0/1 ↔ Gi0/1** con los dos miembros agregados. Analizada con `tshark -r`.

| Protocolo | Frames | Observación |
|-----------|-------:|-------------|
| STP (RSTP) | 72 | BPDU cada 2 s para VLAN 10 y 20, `Root = 24576/10` y `24576/20` (SW-CORE-01), `Port = 0x8041` (puerto 65 = Port-channel1) |
| LOOP | 14 | Keepalives de Ethernet de IOS |
| DTP | 6 | Los trunks siguen enviando DTP |
| LACP | 6 | Una LACPDU por extremo cada ~26–27 s |
| CDP | 2 | `SW-ACCESO-01 / GigabitEthernet0/1` y `SW-CORE-01 / GigabitEthernet0/1` |
| ICMP / ARP | **0** | Ningún frame de datos en todo el intervalo |

LACPDU de SW-CORE-01 (filtro `lacp`):
```
Actor State: 0x3d, LACP Activity, Aggregation, Synchronization, Collecting, Distributing
    .... ...1 = LACP Activity: Active
    .... ..0. = LACP Timeout: Long Timeout
    .... 1... = Synchronization: In Sync
    ...1 .... = Collecting: Enabled
    ..1. .... = Distributing: Enabled
```

**Interpretación:**
- **Plano de control:** LACP declara Gi0/1 plenamente agregado (`In Sync`, `Collecting`, `Distributing`), y los BPDU del Port-channel salen por él.
- **Plano de datos:** no transporta ni un solo frame ICMP o ARP. Coincide con lo observado en la captura del enlace Gi0/3, donde circulaba todo el tráfico de prueba.
- **Timeout:** el bit *LACP Timeout* en `Long Timeout` y el intervalo de ~30 s entre LACPDU explican por qué el extremo remoto tarda tanto en detectar un miembro caído cuando GNS3 no propaga la pérdida de enlace.

---

## 8. Lecciones aprendidas

- **El mapeo de interfaces de GNS3 no coincide con IOS:** GNS3 muestra `Ethernet0`–`Ethernet7` y vIOS-L2 usa `Gi0/0`–`Gi0/3` y `Gi1/0`–`Gi1/3`. Hubo que corregir la configuración inicial por esta diferencia. Quedaron restos de trunk en Gi1/0 y Gi1/3 de SW-CORE-01 (apagados).
- **`no shutdown` en un Port-channel reactiva todos sus miembros:** rebotar Po1 "arreglaba" la conectividad, pero devolvía a `(P)` el puerto apagado a propósito.
- **El estado `(P)`/`(D)` no garantiza el reenvío:** solo Wireshark demostró que el tráfico seguía saliendo por el miembro caído. Un failover se valida con tráfico real, no solo con comandos `show`.
- **El emulador tiene límites:** el defecto se reprodujo tras rebotar el miembro superviviente, tras guardar la configuración y tras reiniciar. Las pruebas de failover de EtherChannel en vIOS-L2 sobre GNS3 no son fiables.

---

## 9. Pendientes

- [ ] `evidencias/topologia.png` (GNS3 → *File > Save screenshot*).
- [ ] Salida capturada de la línea base con ambos miembros en `(P)` y ping funcionando.
- [ ] Captura del enlace Gi0/3 con el tráfico de prueba durante el failover.
- [ ] Práctica B (Break-Fix).

---

## Referencias

- [Lab 1.2 — Enlaces trunk 802.1Q](../lab-1.2-trunks/README.md)
- [`evidencias/resumen_tecnico.md`](evidencias/resumen_tecnico.md): hechos crudos con su fuente
