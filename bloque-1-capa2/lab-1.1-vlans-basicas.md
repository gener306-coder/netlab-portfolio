# Lab 1.1 — VLANs Básicas y Aislamiento de Capa 2

| Campo | Valor |
|-------|-------|
| **Bloque** | 1 — Capa 2 y Switching |
| **Vendors** | Cisco IOS (vIOS-L2) + VPCS |
| **Dificultad** | Básica |
| **Certificación relacionada** | CCNA (2.1 — Configurar y verificar VLANs) |
| **Fecha** | 2026-11-26 |

---

## 1. Objetivo

Segmentar un único switch en dos dominios de broadcast independientes (VENTAS y SISTEMAS), verificar la conectividad dentro de cada VLAN y el aislamiento total entre ellas, y aplicar una medida básica de hardening deshabilitando los puertos no utilizados.

- [x] Crear las VLAN 10 (VENTAS) y 20 (SISTEMAS) en SW-CORE-01
- [x] Asignar los puertos de acceso a cada VLAN
- [x] Deshabilitar los puertos sin uso (Gi1/0 – Gi1/3)
- [x] Verificar conectividad intra-VLAN y aislamiento inter-VLAN
- [x] Validar la tabla MAC y el aislamiento con Wireshark

---

## 2. Topología

```mermaid
graph TB
    SW["SW-CORE-01<br/>Cisco vIOS-L2"]

    subgraph V10["VLAN 10 — VENTAS (192.168.10.0/24)"]
        PC1["PC1<br/>.11"]
        PC2["PC2<br/>.12"]
    end

    subgraph V20["VLAN 20 — SISTEMAS (192.168.20.0/24)"]
        PC3["PC3<br/>.11"]
        PC4["PC4<br/>.12"]
    end

    PC1 --- |Gi0/0| SW
    PC2 --- |Gi0/1| SW
    PC3 --- |Gi0/2| SW
    PC4 --- |Gi0/3| SW

    OFF["Gi1/0 – Gi1/3<br/>shutdown"] -.- SW
```

---

## 3. Tabla de Direccionamiento IP

| Dispositivo | Interfaz | Dirección IP | Máscara | Gateway | VLAN | Puerto en SW |
|-------------|----------|--------------|---------|---------|:----:|:------------:|
| PC1 | eth0 | 192.168.10.11 | 255.255.255.0 | — | 10 | Gi0/0 |
| PC2 | eth0 | 192.168.10.12 | 255.255.255.0 | — | 10 | Gi0/1 |
| PC3 | eth0 | 192.168.20.11 | 255.255.255.0 | — | 20 | Gi0/2 |
| PC4 | eth0 | 192.168.20.12 | 255.255.255.0 | — | 20 | Gi0/3 |

> Sin gateway: el laboratorio es puramente de Capa 2. El enrutamiento entre VLANs se aborda en el Bloque 2 (Router-on-a-Stick).

### Asignación de puertos

| Puerto | VLAN | Nombre | Estado |
|--------|:----:|--------|--------|
| Gi0/0 – Gi0/1 | 10 | VENTAS | Activo (access) |
| Gi0/2 – Gi0/3 | 20 | SISTEMAS | Activo (access) |
| Gi1/0 – Gi1/3 | — | — | `shutdown` (deshabilitado) |

---

## 4. Configuración Clave

### 4.1 SW-CORE-01 — Cisco vIOS-L2

```cisco
hostname SW-CORE-01
!
vlan 10
 name VENTAS
vlan 20
 name SISTEMAS
!
interface range GigabitEthernet0/0 - 1
 switchport mode access
 switchport access vlan 10
 no shutdown
!
interface range GigabitEthernet0/2 - 3
 switchport mode access
 switchport access vlan 20
 no shutdown
!
interface range GigabitEthernet1/0 - 3
 shutdown
!
end
write memory
```

### 4.2 PC1 – PC4 — VPCS

```text
PC1> ip 192.168.10.11/24
PC1> save

PC2> ip 192.168.10.12/24
PC2> save

PC3> ip 192.168.20.11/24
PC3> save

PC4> ip 192.168.20.12/24
PC4> save
```

---

## 5. Pruebas de Verificación

| # | Equipo | Comando | Resultado esperado | ✔ |
|:-:|--------|---------|--------------------|:-:|
| 1 | SW-CORE-01 | `show vlan brief` | VLAN 10 con Gi0/0–Gi0/1 y VLAN 20 con Gi0/2–Gi0/3 | ☑ |
| 2 | SW-CORE-01 | `show interfaces status` | Gi1/0–Gi1/3 en estado `disabled` | ☑ |
| 3 | PC1 | `ping 192.168.10.12` | Respuesta exitosa (intra-VLAN 10) | ☑ |
| 4 | PC3 | `ping 192.168.20.12` | Respuesta exitosa (intra-VLAN 20) | ☑ |
| 5 | PC1 | `ping 192.168.20.11` | Falla: `No gateway found` (aislamiento inter-VLAN) | ☑ |
| 6 | SW-CORE-01 | `show mac address-table` | 4 entradas: 2 en VLAN 10 y 2 en VLAN 20 | ☑ |

### Salida relevante

Salidas reales capturadas en SW-CORE-01:

```text
SW-CORE-01# show interfaces status

Port      Name               Status       Vlan       Duplex  Speed Type
Gi0/0                        connected    10           auto   auto unknown
Gi0/1                        connected    10           auto   auto unknown
Gi0/2                        connected    20           auto   auto unknown
Gi0/3                        connected    20           auto   auto unknown
Gi1/0                        disabled     1            auto   auto unknown
Gi1/1                        disabled     1            auto   auto unknown
Gi1/2                        disabled     1            auto   auto unknown
Gi1/3                        disabled     1            auto   auto unknown
```

```text
SW-CORE-01# show mac address-table
          Mac Address Table
-------------------------------------------
Vlan    Mac Address       Type        Ports
----    -----------       --------    -----
  10    0050.7966.6800    DYNAMIC     Gi0/0
  10    0050.7966.6801    DYNAMIC     Gi0/1
  20    0050.7966.6802    DYNAMIC     Gi0/2
  20    0050.7966.6803    DYNAMIC     Gi0/3
Total Mac Addresses for this criterion: 4
```

```text
PC1> ping 192.168.20.11 -c 2

No gateway found
```

> Salida real capturada el 2026-11-27 en la consola de PC1 (192.168.10.11/24, gateway `0.0.0.0`). Esa PC1 tiene el mismo direccionamiento y la misma ausencia de gateway que en este lab.
>
> VPCS no tiene gateway configurado y el destino está fuera de su subred, así que descarta el paquete sin enviarlo. Aun con un gateway, el tráfico no cruzaría de VLAN sin un dispositivo de Capa 3.

---

## 6. Capturas / Análisis (Wireshark)

| Enlace capturado | Filtro aplicado | Qué se observa |
|------------------|-----------------|----------------|
| SW-CORE-01 Gi0/2 ↔ PC3 | `ip.addr == 192.168.10.0/24 \|\| arp.src.proto_ipv4 == 192.168.10.0/24` | **0 paquetes**: ningún tráfico de VLAN 10 alcanza el puerto de PC3 |
| SW-CORE-01 Gi0/2 ↔ PC3 | `icmp` | Solo el ICMP entre PC3 y PC4 (192.168.20.0/24) |

**Procedimiento:**

1. Iniciar la captura en el enlace Gi0/2 ↔ PC3 desde GNS3.
2. Generar tráfico en VLAN 10: `ping 192.168.10.12 -t` desde PC1 (incluye ARP broadcast).
3. Aplicar el filtro de VLAN 10 sobre la captura.

**Análisis:**
Incluso los broadcasts ARP de PC1 (destino `ff:ff:ff:ff:ff:ff`), que el switch inunda por todos los puertos, quedan confinados a los puertos de la VLAN 10. Esto confirma que cada VLAN es un **dominio de broadcast independiente**: el switch solo inunda las tramas hacia los puertos que pertenecen a la misma VLAN de origen.

Las tramas capturadas en un puerto de acceso **no llevan etiqueta 802.1Q**: el switch etiqueta internamente y retira la etiqueta al entregar la trama al host. Las etiquetas solo serán visibles en enlaces troncales (Lab 1.2).

<!-- Pendiente: agregar la captura de Wireshark
![Captura en el puerto de PC3](capturas/lab-1.1-captura-pc3.png)
-->

---

## 7. Lecciones Aprendidas

- **Aging time de la tabla MAC:** al revisar la tabla sin tráfico reciente en la VLAN 10, las MAC de PC1 y PC2 ya habían expirado (*aging time* de 300 s por defecto) y solo volvieron a aparecer tras generar tráfico nuevo. Antes de auditar la tabla MAC hay que generar tráfico (p. ej. un `ping`) o tener en cuenta el temporizador.
- **Verificación de puertos apagados:** `show vlan brief` sigue listando los puertos en `shutdown` dentro de la VLAN 1, por lo que no sirve para comprobar si están deshabilitados. El comando correcto para auditarlo es `show interfaces status`, donde aparecen con estado `disabled`.
- **VLANs predefinidas en la imagen vIOS-L2:** la imagen trae las VLAN 100, 200 y 300 ya creadas. En un entorno de producción conviene auditarlas y eliminarlas (`no vlan 100,200,300`) para no dejar segmentos que nadie documentó.
- **Vocabulario técnico:** cada VLAN es un **dominio de broadcast independiente** en Capa 2.

---

## Referencias

- [Cisco — Configuring VLANs](https://www.cisco.com/c/en/us/support/docs/lan-switching/vlan/10023-3.html)
- [GNS3 — VPCS Documentation](https://docs.gns3.com/docs/emulators/vpcs/)
