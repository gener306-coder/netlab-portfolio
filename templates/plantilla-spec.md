# Spec — Lab X.Y: <Nombre del laboratorio>

| Campo | Valor |
|-------|-------|
| **Bloque** | X — <Nombre del bloque> |
| **Certificación relacionada** | CCNA 200-301 / MTCNA (tema del temario) |
| **Estado del spec** | Borrador / Aprobado |
| **Fecha** | AAAA-MM-DD |

> Fase 1 del ciclo SDD. Este documento es el **contrato** del laboratorio: no se aprovisiona la topología (Fase 2) hasta que esté aprobado.

---

## 1. Contexto del cliente

Escenario de negocio que justifica el laboratorio, escrito como si fuera un requerimiento real.

> *Ejemplo de redacción:* "La empresa X tiene dos departamentos que comparten switch y necesita aislar su tráfico sin comprar hardware adicional."

- **Organización:** <tipo de empresa / sede>
- **Problema actual:** <qué falla o qué falta>
- **Resultado esperado por el negocio:** <qué debe lograrse>

---

## 2. Requisitos técnicos

| ID | Requisito | Prioridad |
|----|-----------|:---------:|
| RT-01 | <p. ej. Crear VLAN 10 (VENTAS) y VLAN 20 (SISTEMAS)> | Alta |
| RT-02 | <requisito> | Alta |
| RT-03 | <requisito> | Media |

### Equipos

| Hostname | Imagen | Rol |
|----------|--------|-----|
| <SW-CORE-01> | Cisco vIOS-L2 | <Switch de acceso> |
| <R1> | MikroTik CHR / Cisco c7200 | <Router> |
| <PC1> | VPCS | Host final |

### Cableado

| Origen | Interfaz | Destino | Interfaz | Tipo de enlace |
|--------|----------|---------|----------|----------------|
| <SW-CORE-01> | Gi0/0 | <PC1> | eth0 | Acceso VLAN 10 |
| <SW-CORE-01> | Gi0/1 | <R1> | ether1 | Trunk 802.1Q |

---

## 3. Tabla de Direccionamiento

| Dispositivo | Interfaz | Dirección IP | Máscara / Prefijo | Gateway | VLAN |
|-------------|----------|--------------|-------------------|---------|:----:|
| <PC1> | eth0 | <x.x.x.x> | </24> | <x.x.x.x> | <10> |

### Plan de VLANs *(si aplica)*

| VLAN | Nombre | Subred | Puertos |
|:----:|--------|--------|---------|
| <10> | <VENTAS> | <192.168.10.0/24> | <Gi0/0 – Gi0/1> |

---

## 4. Restricciones de seguridad

| ID | Restricción | Justificación |
|----|-------------|---------------|
| RS-01 | <p. ej. Puertos sin uso en `shutdown`> | <Reducir superficie de ataque> |
| RS-02 | <p. ej. No usar VLAN 1 para tráfico de usuarios> | <Buena práctica> |
| RS-03 | <restricción> | <justificación> |

---

## 5. Criterios de aceptación verificables

Cada criterio debe poder comprobarse con un comando de **solo lectura** o una captura. Se usan en la Fase 4 (Auditoría).

| ID | Criterio | Equipo | Comando de verificación | Resultado esperado | Cumple |
|----|----------|--------|-------------------------|--------------------|:------:|
| CA-01 | <Conectividad intra-VLAN 10> | <PC1> | `ping <IP PC2>` | <0% pérdida> | ☐ |
| CA-02 | <Aislamiento inter-VLAN> | <PC1> | `ping <IP PC3>` | <Sin respuesta> | ☐ |
| CA-03 | <Puertos sin uso deshabilitados> | <SW-CORE-01> | `show interfaces status` | <Estado `disabled`> | ☐ |
| CA-04 | <Evidencia de tráfico> | Wireshark | Filtro `<filtro>` | <Qué debe / no debe verse> | ☐ |

---

## 6. Presupuesto estimado de RAM

> Límite del entorno: **~3.5 GB (3584 MB) de RAM asignada simultánea.**

| Imagen | RAM por nodo | Cantidad | Subtotal |
|--------|-------------:|:--------:|---------:|
| Cisco vIOS-L2 | 768 MB | <n> | <n × 768> MB |
| Cisco c7200 | 256 MB | <n> | <n × 256> MB |
| MikroTik CHR | 256 MB | <n> | <n × 256> MB |
| VPCS | Mínima | <n> | ~0 MB |
| **Total** | | | **<total> MB** |

- [ ] El total está por debajo de 3584 MB.

---

## Aprobación

- [ ] Spec revisado y aprobado por el estudiante → se habilita la Fase 2 (Aprovisionamiento).
