# Bloque 0 — Infraestructura del Laboratorio

**Estado:** ✅ Completado y validado

Documentación del entorno de emulación sobre el que se ejecutan todos los laboratorios del portafolio.

---

## 1. Hardware

| Componente | Especificación |
|------------|----------------|
| Equipo | HP EliteBook 840 G5 |
| Memoria RAM | 8 GB |
| Swap | Archivo de 4 GB en `/swapfile` |
| Virtualización | Intel VT-x activa (BIOS) |

### Verificación

```bash
# Soporte de virtualización por hardware (debe devolver > 0)
egrep -c '(vmx|svm)' /proc/cpuinfo

# KVM disponible
kvm-ok

# Swap activo
swapon --show
free -h
```

---

## 2. Sistema Operativo

| Componente | Valor |
|------------|-------|
| Distribución | Linux Mint |
| Entorno de escritorio | XFCE |

---

## 3. Motor de Emulación y Herramientas

| Herramienta | Función |
|-------------|---------|
| **KVM/QEMU** | Hipervisor con aceleración por hardware para las imágenes de red |
| **GNS3 (nativo)** | Orquestación de topologías, ejecutado localmente sin VM intermedia |
| **ubridge** | Conexión de enlaces entre nodos y captura de tráfico |
| **Wireshark** | Análisis de paquetes en vivo sobre los enlaces de GNS3 |
| **xfce4-terminal + telnet** | Acceso a las consolas serie de los dispositivos |

### Permisos de usuario

El usuario pertenece a los grupos necesarios para ejecutar GNS3 sin privilegios de root:

| Grupo | Propósito |
|-------|-----------|
| `kvm` | Acceso a `/dev/kvm` para aceleración por hardware |
| `libvirt` | Gestión de recursos de virtualización |
| `ubridge` | Creación de enlaces y captura de tráfico entre nodos |
| `wireshark` | Captura de paquetes sin `sudo` |

```bash
sudo usermod -aG kvm,libvirt,ubridge,wireshark $USER
# Verificación (tras cerrar y volver a iniciar sesión)
groups
```

---

## 4. Imágenes Operativas

| Parámetro | MikroTik CHR | Cisco vIOS-L2 |
|-----------|--------------|---------------|
| Rol | Router | Switch multicapa (L2/L3) |
| Sistema | RouterOS v7 | IOS (vIOS-L2) |
| Formato de disco | Raw (`.img`) | qcow2 (convertido desde VMDK) |
| RAM asignada | 256 MB | 768 MB |
| Interfaces | 4 | 8 × Gigabit (adaptador `e1000`) |
| Interfaz de disco | IDE (predeterminada de QEMU) | IDE |
| Consola | telnet | telnet |

### Conversión de Cisco vIOS-L2 (VMDK → qcow2)

```bash
qemu-img convert -f vmdk -O qcow2 vIOS-L2.vmdk vIOS-L2.qcow2
qemu-img info vIOS-L2.qcow2
```

> **Nota:** las imágenes de los dispositivos no se incluyen en el repositorio (ver `.gitignore`) por motivos de licencia y tamaño.

---

## 5. Nota Técnica: ¿Por qué GNS3 nativo sobre KVM y no EVE-NG?

Con **8 GB de RAM** físicos, cada megabyte destinado a la capa de virtualización es un megabyte menos para los nodos de la topología.

- **EVE-NG** (y la GNS3 VM) se ejecutan como una **máquina virtual completa** dentro del host. Esto implica reservar RAM fija para su propio sistema operativo y añade una capa de virtualización anidada (*nested virtualization*), con la consiguiente penalización de rendimiento.
- **GNS3 nativo** lanza los procesos QEMU **directamente sobre el kernel del host** con aceleración KVM, sin hipervisor intermedio. La RAM se asigna únicamente a los nodos en ejecución.

| Criterio | GNS3 nativo + KVM | EVE-NG |
|----------|-------------------|--------|
| Capas de virtualización | 1 (host → nodo) | 2 (host → VM EVE-NG → nodo) |
| RAM reservada para la plataforma | Mínima (proceso GNS3) | Fija (SO de la VM) |
| Rendimiento de CPU | Nativo con KVM | Penalizado por virtualización anidada |
| Integración con Wireshark | Directa en el host | Requiere integración adicional |

**Resultado:** con esta arquitectura es posible ejecutar simultáneamente topologías de varios nodos (p. ej. 2× vIOS-L2 + 2× CHR = 2 × 768 MB + 2 × 256 MB = 2048 MB de RAM asignada teórica) manteniendo margen para el sistema operativo, con el *swapfile* de 4 GB como colchón ante picos de consumo.
