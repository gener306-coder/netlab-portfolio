# Lab X.Y — <Nombre del laboratorio>

| Campo | Valor |
|-------|-------|
| **Bloque** | X — <Nombre del bloque> |
| **Vendors** | Cisco IOS / MikroTik RouterOS / Linux |
| **Dificultad** | Básica / Intermedia / Avanzada |
| **Certificación relacionada** | CCNA / MTCNA |
| **Fecha** | AAAA-MM-DD |

---

## 1. Objetivo

Describir en 2–3 líneas qué se configura, qué problema resuelve y qué competencia se valida.

- [ ] Objetivo específico 1
- [ ] Objetivo específico 2
- [ ] Objetivo específico 3

---

## 2. Topología

```mermaid
graph LR
    PC1["PC1<br/>VLAN 10"] --- |Gi0/1| SW1["SW1<br/>Cisco vIOS-L2"]
    PC2["PC2<br/>VLAN 20"] --- |Gi0/2| SW1
    SW1 --- |"Gi0/0 ↔ ether2<br/>Trunk 802.1Q"| R1["R1<br/>MikroTik CHR"]
    R1 --- |ether1| WAN(("Internet / NAT"))
```

> Archivo de proyecto GNS3: `topologia/<nombre>.gns3` (opcional)

---

## 3. Tabla de Direccionamiento IP

| Dispositivo | Interfaz | Dirección IP | Máscara | Gateway | VLAN | Descripción |
|-------------|----------|--------------|---------|---------|:----:|-------------|
| R1 | ether1 | DHCP | — | — | — | WAN |
| R1 | vlan10 | 192.168.10.1 | 255.255.255.0 | — | 10 | Gateway VLAN 10 |
| R1 | vlan20 | 192.168.20.1 | 255.255.255.0 | — | 20 | Gateway VLAN 20 |
| SW1 | Vlan99 | 192.168.99.2 | 255.255.255.0 | 192.168.99.1 | 99 | Gestión |
| PC1 | eth0 | 192.168.10.10 | 255.255.255.0 | 192.168.10.1 | 10 | Host |
| PC2 | eth0 | 192.168.20.10 | 255.255.255.0 | 192.168.20.1 | 20 | Host |

---

## 4. Configuración Clave

### 4.1 SW1 — Cisco vIOS-L2

```cisco
hostname SW1
!
vlan 10
 name USUARIOS
vlan 20
 name SERVIDORES
!
interface GigabitEthernet0/0
 description TRUNK-a-R1
 switchport trunk encapsulation dot1q
 switchport mode trunk
!
interface GigabitEthernet0/1
 switchport mode access
 switchport access vlan 10
!
```

### 4.2 R1 — MikroTik RouterOS v7

```routeros
/system identity set name=R1
/interface vlan
add interface=ether2 name=vlan10 vlan-id=10
add interface=ether2 name=vlan20 vlan-id=20
/ip address
add address=192.168.10.1/24 interface=vlan10
add address=192.168.20.1/24 interface=vlan20
```

### 4.3 PC1 — Linux

```bash
sudo ip addr add 192.168.10.10/24 dev eth0
sudo ip route add default via 192.168.10.1
```

> Configuraciones completas en `configs/<equipo>.txt` (opcional).

---

## 5. Pruebas de Verificación

| # | Equipo | Comando | Resultado esperado | ✔ |
|:-:|--------|---------|--------------------|:-:|
| 1 | SW1 | `show vlan brief` | VLAN 10 y 20 activas con puertos asignados | ☐ |
| 2 | SW1 | `show interfaces trunk` | Gi0/0 en modo trunk, VLANs 10,20 permitidas | ☐ |
| 3 | R1 | `/interface vlan print` | vlan10 y vlan20 en estado `R` (running) | ☐ |
| 4 | R1 | `/ip address print` | Direcciones asignadas a cada VLAN | ☐ |
| 5 | PC1 | `ping -c 4 192.168.20.10` | 0% de pérdida de paquetes | ☐ |

### Salida relevante

```text
SW1# show interfaces trunk
Port        Mode         Encapsulation  Status        Native vlan
Gi0/0       on           802.1q         trunking      1
...
```

---

## 6. Capturas / Análisis (Wireshark)

| Enlace capturado | Filtro aplicado | Qué se observa |
|------------------|-----------------|----------------|
| SW1 Gi0/0 ↔ R1 ether2 | `vlan.id == 10` | Tramas etiquetadas 802.1Q con VID 10 |
| PC1 ↔ SW1 | `icmp` | Echo request/reply sin etiqueta (puerto de acceso) |

**Análisis:**
Explicar los campos relevantes del paquete (p. ej. TPID `0x8100`, PCP, VID) y relacionarlos con la configuración aplicada.

![Captura 802.1Q](capturas/captura-01.png)

---

## 7. Lecciones Aprendidas

- **Problema encontrado:** <descripción>
  - **Causa raíz:** <análisis>
  - **Solución:** <acción aplicada>
- **Diferencias entre vendors:** <p. ej. Cisco usa `switchport mode trunk`, MikroTik define VLANs como interfaces virtuales>
- **Aplicación en producción:** <cómo se usaría en un entorno real>

---

## Referencias

- [Documentación Cisco](https://www.cisco.com/c/en/us/support/index.html)
- [MikroTik RouterOS Manual](https://help.mikrotik.com/docs/)
