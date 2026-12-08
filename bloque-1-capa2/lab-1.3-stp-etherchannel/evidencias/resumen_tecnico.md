# Resumen técnico — Lab 1.3: STP y EtherChannel

> Volcado de **hechos crudos** para redactar el `README.md` y los Post-Mortem.
> No es documentación final. Cada dato indica su fuente:
> - **[C]** capturado por Claude Code en solo lectura (salida literal en [`auditoria.log`](auditoria.log) o en la sesión de auditoría del 2026-12-07).
> - **[E]** reportado por el estudiante (no verificado por Claude Code).
> - **[T]** dato teórico o de comportamiento documentado de Cisco IOS (no medido en este lab).

---

## 1. Metadatos

| Campo | Valor |
|-------|-------|
| Lab | 1.3 — STP y EtherChannel (Bloque 1: Capa 2 y Switching) |
| Proyecto GNS3 | `03-stp-etherchannel` (`b3b631b4-0920-4410-9350-74e0f25cf0d2`) [C] |
| Fecha | 2026-12-07 [C] |
| Equipos | 2× `Cisco-IOSvL2` (SW-CORE-01, SW-ACCESO-01) + 4× VPCS (PC1–PC4) [C] |
| RAM asignada | 2 × 768 MB = 1536 MB (límite 3584 MB) [C] |
| IOS | `version 15.0` (vIOS-L2) [C] |
| Configuraciones | [`../configs/SW-CORE-01.cfg`](../configs/SW-CORE-01.cfg), [`../configs/SW-ACCESO-01.cfg`](../configs/SW-ACCESO-01.cfg) [C] |
| Despliegue | `tools/gns3_lab.py deploy` desde una topología JSON. Nodos y cableado creados por Claude Code; IPs de VPCS pre-configuradas por Claude Code; **switches configurados a mano por el estudiante** |

---

## 2. Topología y direccionamiento [C]

| Origen | Interfaz IOS | Adaptador GNS3 | Destino | Interfaz | Rol |
|--------|--------------|:--------------:|---------|----------|-----|
| SW-CORE-01 | Gi0/0 | e0 | PC1 | eth0 | Acceso VLAN 10 |
| SW-CORE-01 | Gi0/2 | e2 | PC3 | eth0 | Acceso VLAN 20 |
| SW-ACCESO-01 | Gi0/0 | e0 | PC2 | eth0 | Acceso VLAN 10 |
| SW-ACCESO-01 | Gi0/2 | e2 | PC4 | eth0 | Acceso VLAN 20 |
| SW-CORE-01 | Gi0/1 | e1 | SW-ACCESO-01 | Gi0/1 | Miembro Po1 |
| SW-CORE-01 | Gi0/3 | e3 | SW-ACCESO-01 | Gi0/3 | Miembro Po1 |

- **Mapeo de puertos:** GNS3 muestra el template `Cisco-IOSvL2` como `e0`…`e7`, pero IOS los nombra `Gi0/0–Gi0/3` y `Gi1/0–Gi1/3` (adapter N → Gi0/N para N = 0–3). El estudiante tuvo que corregir sus interfaces por esta diferencia [E]. CDP confirmó los enlaces Gi0/1↔Gi0/1 y Gi0/3↔Gi0/3 [C].

| Host | IP/Máscara | Gateway | MAC | VLAN |
|------|------------|---------|-----|:----:|
| PC1 | 192.168.10.11/24 | 0.0.0.0 | 00:50:79:66:68:00 | 10 |
| PC2 | 192.168.10.12/24 | 0.0.0.0 | 00:50:79:66:68:02 | 10 |
| PC3 | 192.168.20.11/24 | 0.0.0.0 | 00:50:79:66:68:01 | 20 |
| PC4 | 192.168.20.12/24 | 0.0.0.0 | 00:50:79:66:68:03 | 20 |

---

## 3. Práctica A — Configuración implementada [C]

Extraída de `configs/*.cfg`:

| Elemento | SW-CORE-01 | SW-ACCESO-01 |
|----------|------------|--------------|
| STP | `spanning-tree mode rapid-pvst` | `spanning-tree mode rapid-pvst` |
| Prioridad STP | `spanning-tree vlan 10,20 priority 24576` → **root de VLAN 10 y 20** | Por defecto (32768) → root port `Po1` |
| EtherChannel | `interface Port-channel1` + `channel-group 1 mode active` en Gi0/1 y Gi0/3 (LACP) | Igual (LACP `active`/`active`) |
| Trunk | Po1 y miembros: `encapsulation dot1q`, `allowed vlan 10,20`, `mode trunk` | Igual |
| Puertos de acceso | Gi0/0 (VLAN 10), Gi0/2 (VLAN 20) con `spanning-tree portfast` | Igual |
| Puertos sin uso | Gi1/0–Gi1/3 en `shutdown` | Gi1/0–Gi1/3 en `shutdown` |
| VTP | `transparent` | `transparent` |

Verificaciones del estado actual (2026-12-07 15:58, ver `auditoria.log`) [C]:
- `show spanning-tree summary`: SW-CORE-01 → `Root bridge for: VLAN0010, VLAN0020`; ambas VLAN con 2 puertos en Forwarding y 0 en Blocking en cada switch.
- `show interfaces trunk`: Po1 `on`, `802.1q`, `trunking`, VLAN `10,20` permitidas y en forwarding en los dos switches.
- `show spanning-tree`: Po1 es puerto `Desg FWD` en SW-CORE-01 y `Root FWD` (cost 4) en SW-ACCESO-01. Gi0/0 y Gi0/2 aparecen como `Edge` (PortFast).
- Con dos enlaces físicos agregados en Po1, STP ve un único enlace lógico: no hay puertos bloqueados.

Línea base con Gi0/1 y Gi0/3 en `(P)`: el ping PC1 → PC2 funcionaba sin problemas [E]. Confirmada después [C] en el bloque "Línea base restaurada" de `auditoria.log` (2026-12-07 16:36): Gi0/3 de SW-CORE-01 reactivado en el `running-config` por Claude Code antes de la Práctica B, ambos miembros en `(P)` y pings PC1↔PC2 y PC3↔PC4 3/3 en los cuatro sentidos.

### Observaciones de configuración [C]
- **Restos en SW-CORE-01:** Gi1/0 y Gi1/3 tienen `switchport trunk encapsulation dot1q`, `switchport trunk allowed vlan 10,20` y `switchport mode trunk`, aunque están en `shutdown` y fuera del channel-group. Proceden de la corrección del mapeo de interfaces. No afectan al funcionamiento.
- **Modo DTP de los puertos de acceso:** `Administrative Mode: dynamic desirable` / `Operational Mode: static access` en Gi0/0 de ambos switches. No tienen `switchport mode access` ni `switchport host`.
- **Balanceo:** `show etherchannel load-balance` → `src-dst-ip` (no aparece en el `running-config`, es el valor activo en vIOS-L2).
- **LACP:** ambos extremos con flags `SA` (Slow LACPDUs, modo Active).

---

## 4. Incidente durante la prueba de failover (Práctica A)

### 4.1 Síntoma
- Con Po1 sano, el estudiante apagó un miembro (`shutdown` en Gi0/3 de SW-CORE-01) para probar la persistencia del EtherChannel. Gi0/3 pasó a `(D)` como se esperaba, pero **el ping PC1 → PC2 pasó a timeout y no se recuperó** [E].
- El mismo patrón se observó con la variante inversa (Gi0/1 apagado): Po1 `(SU)` con un solo miembro `(P)` y conectividad parcial o nula [C].

### 4.2 Hechos observados

**H1 — GNS3 no propaga la caída del enlace al otro extremo** [C]
```
SW-CORE-01   GigabitEthernet0/3 is administratively down, line protocol is down (disabled)
SW-ACCESO-01 GigabitEthernet0/3 is up, line protocol is up (connected)
```
- El extremo remoto solo detecta la pérdida por el timeout de LACP y suspende el puerto: `Gi0/3 SA susp` en SW-ACCESO-01, vecino `0000.0000.0000` con `Age 1831s` [C].
- Con LACP en tasa lenta (flag `S`), el timeout es de 90 s (3 × 30 s) [T]. En hardware real la pérdida de portadora se detecta al instante en los dos extremos [T].

**H2 — `no shutdown` en Po1 reactiva todos los miembros** [E] [T]
- Rebotar `Port-channel1` (`shutdown` / `no shutdown`) restauraba la conectividad, pero **los dos miembros volvían a `(P)`**: el puerto apagado a mano se reactivaba [E].
- En IOS, la configuración aplicada a la interfaz Port-channel se propaga a sus miembros, incluido `no shutdown` [T]. Por eso el rebote de Po1 no es válido como workaround: anula la prueba de un solo miembro.

**H3 — Rebotar solo el miembro superviviente no recupera el tráfico** [E] [C]
- Con Gi0/3 apagado, el estudiante rebotó Gi0/1 en ambos switches [E]. Gi0/1 volvió a agregarse solo y Gi0/3 conservó su `shutdown` [C]:
```
SW-CORE-01   Po1(SU)  LACP  Gi0/1(P)  Gi0/3(D)
SW-ACCESO-01 Po1(SU)  LACP  Gi0/1(P)  Gi0/3(s)
```
- PC3 → PC4 y PC4 → PC3 siguieron en `timeout` [C].

**H4 — En Wireshark, todo el tráfico sale por Gi0/3 aunque esté apagado** [E]
- El estudiante capturó los dos enlaces entre switches: el tráfico sale por el enlace de Gi0/3 y no pasa por Gi0/1, incluso con Gi0/3 en `shutdown` [E].

**H8 — La captura del enlace Gi0/1: LACP lo da por agregado, pero no lleva datos** [C] (`captura-trunk-gi0-1.pcap`, convertida desde `lacp.pcapng` del estudiante; 100 frames, 70 s, 2026-12-07 11:40–11:41)
- CDP en la captura identifica el enlace: `Device ID: SW-ACCESO-01 Port ID: GigabitEthernet0/1` y `Device ID: SW-CORE-01 Port ID: GigabitEthernet0/1`.
- LACPDU de ambos switches con `Actor State: 0x3d` → `LACP Activity: Active`, `LACP Timeout: Long Timeout`, `Synchronization: In Sync`, `Collecting: Enabled`, `Distributing: Enabled` (flags `**DCSG*A`).
- Intervalo entre LACPDU: SW-ACCESO-01 5.27 s → 31.25 s → 58.83 s; SW-CORE-01 8.99 s → 35.82 s → 63.30 s (unos 26–27 s, tasa lenta).
- Jerarquía de protocolos: STP 72, LOOP 14, DTP 6, LACP 6, CDP 2. **0 frames ICMP o ARP** en 70 s.
- Los BPDU RSTP salen con `Port = 0x8041` (puerto 65 = Port-channel1) por este enlace: el plano de control sí usa Gi0/1.

**H5 — Persiste tras guardar la configuración y reiniciar** [E]
- Con Gi0/3 apagado, configuración guardada y switches reiniciados, el comportamiento fue el mismo [E].

**H6 — Tras el reinicio, el ARP cruza pero el unicast no** [C] (2026-12-07 15:59, ver `auditoria.log`)
```
SW-CORE-01#   20  0050.7966.6803 (PC4)  DYNAMIC  Gi0/1
SW-ACCESO-01# 20  0050.7966.6801 (PC3)  DYNAMIC  Gi0/1
PC3> ping 192.168.20.12 -c 3   → icmp_seq=1..3 timeout
PC4> ping 192.168.20.11 -c 3   → icmp_seq=1..3 timeout
PC2> ping 192.168.10.11 -c 3   → host (192.168.10.11) not reachable
```
- En VLAN 20, cada switch aprendió la MAC remota en Gi0/1: los broadcasts ARP cruzaron por el miembro superviviente. En VPCS, `timeout` (a diferencia de `not reachable`) indica que el ARP se resolvió y falló el ICMP.
- Coincide con H4: el unicast se sigue enviando por Gi0/3.
- En VLAN 10, PC2 → PC1 no resolvió ARP (`not reachable`) y SW-CORE-01 no tenía entradas de VLAN 10. **Diferencia entre VLANs observada y no explicada.**

**H7 — Antes del reinicio, MAC aprendidas en puertos físicos caídos** [C] (sesión de auditoría del 2026-12-07, antes del reinicio)
```
SW-CORE-01#    10  0050.7966.6802 (PC2)  DYNAMIC  Gi0/3   ← Gi0/3 en shutdown en ese momento
SW-ACCESO-01#  10  0050.7966.6800 (PC1)  DYNAMIC  Gi0/3   ← Gi0/3 suspendido
```
- vIOS-L2 muestra las MAC asociadas al puerto físico miembro y no a `Po1`, y esas entradas no se movieron al miembro superviviente cuando Gi0/3 salió del bundle.

### 4.3 Evidencia descartada [C]
- `show etherchannel 1 port-channel` muestra `Load 00` / `No of bits 0` en el miembro activo, y `show interfaces Port-channel1` muestra `0 packets output`. Al principio se interpretó como hash buckets no reasignados, pero **los mismos valores aparecen en un bundle recién formado**. vIOS-L2 probablemente no implementa esos contadores. **No usar como prueba.**

### 4.4 Conclusión técnica
- La configuración de STP, LACP y trunk es correcta y coherente en ambos switches: ninguna línea del `running-config` explica la pérdida de tráfico [C].
- La causa más probable es un **defecto del plano de datos de vIOS-L2 en EtherChannel**: el reenvío unicast queda asociado al miembro Gi0/3 y no conmuta al miembro superviviente (H3, H4, H6, H7), y persiste tras reiniciar (H5).
- GNS3 agrava el escenario porque no propaga la caída del enlace (H1).
- En hardware real, el failover de un miembro de LACP debería ser transparente para el tráfico [T].
- **No se encontró un workaround** que mantenga el miembro apagado y restaure el tráfico. El rebote de Po1 lo restaura solo porque reactiva todos los miembros (H2).

---

## 5. Práctica B — Reto Difícil / Break-Fix

### 5.1 Diseño del reto
- Ticket *Break-Fix* con 3 fallas de configuración inyectadas por Claude Code por Telnet el 2026-12-07, después de restaurar la línea base [C].
- **Restricción por el defecto de vIOS-L2 (sección 4):** ninguna falla toca los miembros del bundle. Reglas del ticket: no reiniciar, no restaurar el `startup-config`, no hacer `shutdown` en Po1 ni en sus miembros.
- Las fallas no se guardaron en el `startup-config`.

### 5.2 Fallas inyectadas [C]

| # | Equipo | Comando inyectado | Síntoma |
|---|--------|-------------------|---------|
| F1 | SW-ACCESO-01 | `interface Port-channel1` → `switchport trunk allowed vlan 10` | VLAN 20 sin paso entre pisos |
| F2 | SW-CORE-01 | `interface GigabitEthernet0/0` → `switchport access vlan 100` | PC1 aislado |
| F3 | SW-ACCESO-01 | `spanning-tree vlan 10,20 priority 4096` | Sin corte de tráfico; SW-ACCESO-01 pasa a root de VLAN 10 y 20 |

Verificación tras la inyección [C, en la sesión, no registrada en `auditoria.log`]:
- Po1 `(SU)` con Gi0/1 y Gi0/3 en `(P)` en los dos switches (bundle intacto).
- Pings PC1→PC2, PC2→PC1, PC3→PC4 y PC4→PC3: `host (...) not reachable` en los cuatro.
- SW-ACCESO-01 → `Root bridge for: VLAN0010, VLAN0020`.

### 5.3 Diagnóstico del estudiante [E]
1. "En SW-ACCESO-01, en `show interfaces trunk`, solo tiene la VLAN 10, falta la 20." → F1.
2. "SW-CORE-01 no es primary root en VLAN 10, solo en la 20." → F3, con descripción inexacta (ver 5.4).
3. "Faltaba asignar la VLAN 10 al puerto Gi0/0 en SW-CORE-01." → F2.

### 5.4 Auditorías de cierre [C] (`auditoria.log`)
- **Primera (22:22):**
  - F1 y F2 corregidas: Po1 `10,20` en los dos lados, `10 VENTAS active Gi0/0` en SW-CORE-01, pings 3/3 en los cuatro sentidos.
  - F3 sigue activa: SW-CORE-01 `Root bridge for: none` en **ambas** VLAN, Root ID `4106`/`4116` frente a su Bridge ID `24586`/`24596`. SW-ACCESO-01 conserva `spanning-tree vlan 10,20 priority 4096`.
- **Segunda (22:32):**
  - SW-CORE-01 pasa a `spanning-tree vlan 10,20 priority 4096` y es root de las dos VLAN.
  - SW-ACCESO-01 sigue en `4096`: empate de prioridad, y el root se decide por la MAC más baja (SW-CORE-01 `0c9d.4ef2.0000`).
  - Criterio funcional cumplido, pero el diseño no es determinista. Se devolvió al estudiante.
- **Final (22:55):**
  - SW-CORE-01 `priority 4096` (root, Bridge ID `4106`/`4116`).
  - SW-ACCESO-01 `priority 8192` (Bridge ID `8202`/`8212`), `Root bridge for: none`.
  - Po1 `(SU)` con los dos miembros en `(P)`, trunk `10,20` en los dos lados, Gi0/0 en VLAN 10 y Gi0/2 en VLAN 20 en ambos switches, pings 3/3 en los cuatro sentidos.

### 5.5 Estado final guardado [C]
- `show startup-config` coincide con la auditoría final en los dos switches.
- Exportación final a `configs/` a las 23:01. Cambios respecto a la exportación de la Práctica A:
  - SW-CORE-01: `priority 24576` → `4096`; `switchport mode access` añadido en Gi0/0; Gi0/3 sin `shutdown`.
  - SW-ACCESO-01: `spanning-tree vlan 10,20 priority 8192` añadido.
- Resultado: root primario SW-CORE-01 (4096) y root secundario SW-ACCESO-01 (8192).

---

## 6. Evidencias pendientes para el README

- [x] `evidencias/topologia.png`: aportada por el estudiante (2026-12-07 23:08).
- [x] Captura de Wireshark publicable: `captura-trunk-gi0-1.pcap` (9 KB). El original `lacp.pcapng` sigue ignorado por Git.
- [x] `captura-trunk-gi0-3.pcap` (4 KB, convertida desde `3.pcapng`, que sigue ignorado). Es del **estado sano final** (23:10, ambos miembros activos), no del failover [C]:
  - CDP: `SW-CORE-01 / GigabitEthernet0/3`.
  - 26 ICMP en VLAN 10: 13 *request* PC1→PC2 y 13 *reply*, seq 11–23.
  - 2 LACPDU con `0x3d`, más DTP, LOOP y CDP.
  - No hay captura de Gi0/3 durante el failover (H4 sigue siendo [E]).
- [x] Salida de la línea base con ambos miembros en `(P)` y ping funcionando (`auditoria.log`, 16:36).
- [ ] Lecciones aprendidas del estudiante (en sus palabras).
- [ ] Decisión del estudiante sobre los restos de configuración en Gi1/0 y Gi1/3 de SW-CORE-01 y el modo DTP de los puertos de acceso (si los corrige antes de publicar, repetir el `export`).
