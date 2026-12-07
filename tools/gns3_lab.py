#!/usr/bin/env python3
"""
gns3_lab.py — Motor de laboratorio para GNS3 2.2.61 (API REST v2 + Telnet).

Solo usa la librería estándar de Python 3. No usa telnetlib: implementa una
negociación Telnet mínima (rechaza todas las opciones IAC) sobre socket puro.

Subcomandos:
  list                                   Proyectos y templates
  status <proyecto>                      Nodos y enlaces de un proyecto
  create-project <nombre>                Crea un proyecto (si no existe)
  deploy <topologia.json>                Despliega nodos y enlaces (con control de RAM)
  start-all <proyecto>                   Arranca todos los nodos
  stop-all <proyecto>                    Detiene todos los nodos
  run-readonly <proyecto> <nodo> "<cmd>" Ejecuta un comando de solo lectura por Telnet
  export <proyecto> <carpeta_lab>        Vuelca configs/ y evidencias/auditoria.log

Formato de <topologia.json>:
  {
    "project_name": "lab-1.3-stp",
    "nodes": [
      {"name": "SW1", "template": "Cisco-IOSvL2", "x": -200, "y": 0},
      {"name": "PC1", "template": "VPCS",         "x": -200, "y": 150}
    ],
    "links": [
      ["SW1", 0, 0, "PC1", 0, 0]
    ]
  }
  Cada enlace: [nodo_a, adapter_a, port_a, nodo_b, adapter_b, port_b].
  En vIOS-L2, GigabitEthernet0/N = adapter N, port 0 (Gi1/0 = adapter 4).
"""

import argparse
import json
import re
import socket
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

API_BASE = "http://localhost:3080/v2"
RAM_LIMIT_MB = 3584
HTTP_TIMEOUT = 15


class LabError(Exception):
    """Error controlado: se muestra al usuario sin traceback."""


# ---------------------------------------------------------------------------
# API REST v2
# ---------------------------------------------------------------------------

def api(method, path, body=None):
    url = API_BASE + path
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        url, data=data, method=method,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT) as resp:
            raw = resp.read()
            return json.loads(raw) if raw else None
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode(errors="replace")
        try:
            detail = json.loads(detail).get("message", detail)
        except (ValueError, AttributeError):
            pass
        raise LabError(f"HTTP {exc.code} en {method} {path}: {detail}") from None
    except urllib.error.URLError as exc:
        raise LabError(
            f"No se puede conectar con GNS3 en {API_BASE} ({exc.reason}). "
            "¿Está GNS3 abierto?"
        ) from None
    except (socket.timeout, TimeoutError):
        raise LabError(f"Tiempo de espera agotado en {method} {url}") from None


def get_projects():
    return api("GET", "/projects") or []


def get_templates():
    return api("GET", "/templates") or []


def find_project(ref):
    projects = get_projects()
    by_id = [p for p in projects if p["project_id"] == ref]
    if by_id:
        return by_id[0]
    by_name = [p for p in projects if p["name"] == ref]
    if not by_name:
        raise LabError(f"No existe ningún proyecto con nombre o ID '{ref}'.")
    if len(by_name) > 1:
        ids = ", ".join(p["project_id"] for p in by_name)
        raise LabError(f"Hay varios proyectos llamados '{ref}'. Usa el UUID: {ids}")
    return by_name[0]


def require_opened(project):
    if project.get("status") != "opened":
        raise LabError(
            f"El proyecto '{project['name']}' está '{project.get('status')}'. "
            "Ábrelo en GNS3 primero."
        )


def ensure_opened(project):
    if project.get("status") != "opened":
        api("POST", f"/projects/{project['project_id']}/open", {})
        project["status"] = "opened"


def get_nodes(project_id):
    return api("GET", f"/projects/{project_id}/nodes") or []


def get_links(project_id):
    return api("GET", f"/projects/{project_id}/links") or []


def find_node(project_id, name):
    nodes = get_nodes(project_id)
    for node in nodes:
        if node["name"] == name or node["node_id"] == name:
            return node
    names = ", ".join(n["name"] for n in nodes) or "(ninguno)"
    raise LabError(f"No existe el nodo '{name}'. Nodos disponibles: {names}")


def template_ram(template):
    try:
        return int(template.get("ram") or 0)
    except (TypeError, ValueError):
        return 0


def print_table(headers, rows):
    rows = [[str(c) for c in r] for r in rows]
    widths = [len(h) for h in headers]
    for row in rows:
        widths = [max(w, len(c)) for w, c in zip(widths, row)]
    fmt = "  ".join(f"{{:<{w}}}" for w in widths)
    print(fmt.format(*headers))
    print(fmt.format(*("-" * w for w in widths)))
    for row in rows:
        print(fmt.format(*row))


# ---------------------------------------------------------------------------
# Telnet mínimo sobre socket
# ---------------------------------------------------------------------------

IAC, DONT, DO, WONT, WILL, SB, SE = 255, 254, 253, 252, 251, 250, 240
ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|\x1b[()][A-Za-z0-9]|\x1b[=>]")
CISCO_PROMPT_RE = re.compile(r"^([\w.\-]+)(\([\w\-]+\))?([>#])\s*$")
MIKROTIK_PROMPT_RE = re.compile(r"^\[([^\]@]+)@([^\]]+)\]\s*(/[\w/ -]*)?>\s*$")
LOGIN_RE = re.compile(r"(username|login|password)\s*:\s*$", re.IGNORECASE)
MORE_RE = re.compile(r"--\s*more\s*--", re.IGNORECASE)


def clean_text(text):
    text = ANSI_RE.sub("", text)
    while "\b" in text:
        new = re.sub(r"[^\b\n]\b", "", text, count=1)
        if new == text:
            text = text.replace("\b", "")
            break
        text = new
    return text.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")


class TelnetConsole:
    """Consola Telnet de un nodo GNS3. Usar siempre con `with`."""

    def __init__(self, host, port, connect_timeout=5):
        if host in ("", "0.0.0.0", "::", None):
            host = "127.0.0.1"
        self.host, self.port = host, port
        try:
            self.sock = socket.create_connection((host, port), timeout=connect_timeout)
        except OSError as exc:
            raise LabError(f"No se puede abrir la consola Telnet {host}:{port} ({exc})") from None
        self.sock.settimeout(0.3)
        self._pending = b""
        self.prompt = ""

    # -- contexto -----------------------------------------------------------
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def close(self):
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.sock.close()

    # -- E/S ----------------------------------------------------------------
    def _negotiate(self, data):
        """Quita las secuencias IAC y rechaza todas las opciones."""
        data = self._pending + data
        self._pending = b""
        out = bytearray()
        i = 0
        while i < len(data):
            byte = data[i]
            if byte != IAC:
                out.append(byte)
                i += 1
                continue
            if i + 1 >= len(data):
                self._pending = data[i:]
                break
            cmd = data[i + 1]
            if cmd == IAC:
                out.append(IAC)
                i += 2
            elif cmd in (DO, DONT, WILL, WONT):
                if i + 2 >= len(data):
                    self._pending = data[i:]
                    break
                opt = data[i + 2]
                if cmd == DO:
                    self.sock.sendall(bytes([IAC, WONT, opt]))
                elif cmd == WILL:
                    self.sock.sendall(bytes([IAC, DONT, opt]))
                i += 3
            elif cmd == SB:
                end = data.find(bytes([IAC, SE]), i)
                if end == -1:
                    self._pending = data[i:]
                    break
                i = end + 2
            else:
                i += 2
        return bytes(out)

    def _recv(self):
        try:
            chunk = self.sock.recv(65535)
        except socket.timeout:
            return None
        if not chunk:
            raise LabError(f"La consola {self.host}:{self.port} cerró la conexión.")
        return self._negotiate(chunk).decode(errors="replace")

    def send(self, line):
        self.sock.sendall(line.encode() + b"\r")

    def read_until_prompt(self, timeout=15, idle=8):
        """Lee hasta ver un prompt al final del búfer (sin salto de línea final)."""
        buf = ""
        start = last_data = time.time()
        while True:
            now = time.time()
            if now - start > timeout or (buf and now - last_data > idle):
                break
            chunk = self._recv()
            if chunk is None:
                text = clean_text(buf)
                if text and not text.endswith("\n"):
                    last = text.rsplit("\n", 1)[-1]
                    if MORE_RE.search(last):
                        self.sock.sendall(b" ")
                        continue
                    if self._is_prompt(last) or LOGIN_RE.search(last):
                        break
                continue
            buf += chunk
            last_data = time.time()
        return clean_text(buf)

    @staticmethod
    def _is_prompt(line):
        line = line.strip()
        return bool(CISCO_PROMPT_RE.match(line) or MIKROTIK_PROMPT_RE.match(line))

    def wake(self):
        """Obtiene el prompt actual sin alterar el modo del dispositivo."""
        self.read_until_prompt(timeout=1.5, idle=1)
        for _ in range(3):
            self.send("")
            text = self.read_until_prompt(timeout=6, idle=3)
            lines = [l for l in text.split("\n") if l.strip()]
            if not lines:
                continue
            last = lines[-1].strip()
            if LOGIN_RE.search(last):
                raise LabError(f"La consola {self.port} pide credenciales ('{last}'). "
                               "Inicia sesión manualmente y vuelve a intentarlo.")
            if self._is_prompt(last):
                self.prompt = last
                return last
        raise LabError(f"No se detectó un prompt en la consola {self.host}:{self.port}.")

    def run(self, command, timeout=20):
        """Ejecuta un comando y devuelve la salida sin el eco ni el prompt final."""
        self.send(command)
        text = self.read_until_prompt(timeout=timeout)
        lines = text.split("\n")
        # Quita el eco del comando: todo hasta la línea que contiene su final.
        # (Con 'terminal width 512' cabe en una línea; si la consola lo envolvió
        # con '$', el final del comando sigue apareciendo en la última línea del eco.)
        tail = command.strip()[-12:]
        for idx, line in enumerate(lines[:6]):
            if tail and tail in line:
                lines = lines[idx + 1:]
                break
        else:
            if lines and not lines[0].strip():
                lines = lines[1:]
        if lines and self._is_prompt(lines[-1]):
            self.prompt = lines[-1].strip()
            lines = lines[:-1]
        return "\n".join(lines).strip("\n")


# ---------------------------------------------------------------------------
# Validación de comandos de solo lectura
# ---------------------------------------------------------------------------

READONLY_FIRST_WORDS = {"show", "sh", "ping", "traceroute", "trace"}
BLOCKED_WORDS = {
    "conf", "config", "configure", "write", "wr", "copy", "erase", "reload",
    "delete", "del", "shutdown", "no", "clear", "debug", "undebug", "format",
    "redirect", "tee", "append", "set", "add", "remove", "unset", "enable",
    "disable", "tclsh", "squeeze", "save", "import", "reboot", "upgrade",
    "terminal", "username", "password",
}
BLOCKED_PREFIXES = ("reset", "reboot", "/system reset", "/system reboot",
                    "/system shutdown", "/interface set", "/file remove")


def validate_readonly(command):
    """Devuelve None si el comando es de solo lectura; si no, el motivo del rechazo."""
    cmd = command.strip()
    low = cmd.lower()
    if not cmd:
        return "comando vacío"
    if any(ch in cmd for ch in ("\n", "\r", ";")):
        return "no se permiten varios comandos encadenados"
    for prefix in BLOCKED_PREFIXES:
        if low.startswith(prefix) or f" {prefix}" in low:
            return f"contiene '{prefix}'"
    tokens = low.split()
    for tok in tokens:
        if tok in BLOCKED_WORDS or tok.startswith(("reset", "reboot")):
            return f"contiene la palabra prohibida '{tok}'"
    first = tokens[0]
    if first.startswith("/"):
        if first in ("/export", "/ping") or "print" in tokens:
            return None
        return "en MikroTik solo se permiten '... print', '/export' y '/ping'"
    if first == "do" and len(tokens) > 1:
        first = tokens[1]
    if first not in READONLY_FIRST_WORDS:
        return f"'{first}' no es un comando de lectura (permitidos: show, ping, traceroute, print, /export)"
    return None


# ---------------------------------------------------------------------------
# Sesiones por plataforma (solo lectura)
# ---------------------------------------------------------------------------

def detect_platform(node, prompt):
    if node["node_type"] == "vpcs":
        return "vpcs"
    if MIKROTIK_PROMPT_RE.match(prompt):
        return "mikrotik"
    return "cisco"


def hostname_from_prompt(prompt, fallback):
    m = MIKROTIK_PROMPT_RE.match(prompt)
    if m:
        return m.group(2).strip()
    m = CISCO_PROMPT_RE.match(prompt)
    return m.group(1) if m else fallback


class CiscoSession:
    """Prepara la consola Cisco para leer y restaura el modo del estudiante al salir."""

    def __init__(self, con):
        self.con = con
        self.in_config = "(config" in con.prompt
        self.elevated = False

    def __enter__(self):
        prefix = "do " if self.in_config else ""
        self.con.run(prefix + "terminal length 0")
        # Evita que IOS envuelva comandos largos a 80 columnas (rompía el eco y los filtros).
        self.con.run(prefix + "terminal width 512")
        if self.con.prompt.endswith(">"):
            self.con.send("enable")
            out = self.con.read_until_prompt(timeout=6)
            last = out.rsplit("\n", 1)[-1].strip()
            if LOGIN_RE.search(last):
                # Hay enable secret: no se adivina. Se cancela y se sigue en modo usuario.
                for _ in range(3):
                    self.con.send("")
                    out = self.con.read_until_prompt(timeout=4)
                print("  ! 'enable' pide contraseña: se continúa en modo usuario.",
                      file=sys.stderr)
            else:
                self.elevated = True
            self.con.prompt = out.rsplit("\n", 1)[-1].strip()
        return self

    def cmd(self, command):
        return ("do " + command) if self.in_config and not command.startswith("do ") else command

    def run(self, command, timeout=30):
        return self.con.run(self.cmd(command), timeout=timeout)

    def __exit__(self, *exc):
        if self.elevated:
            try:
                self.con.run("disable", timeout=5)
            except LabError:
                pass


def clean_running_config(text):
    lines = text.split("\n")
    while lines and (not lines[0].strip() or lines[0].startswith("Building configuration")):
        lines = lines[1:]
    return "\n".join(lines).rstrip() + "\n"


def open_console(node):
    if node.get("status") != "started":
        raise LabError(f"El nodo '{node['name']}' no está encendido ({node.get('status')}).")
    if node.get("console_type") != "telnet" or not node.get("console"):
        raise LabError(f"El nodo '{node['name']}' no tiene consola Telnet.")
    return TelnetConsole(node.get("console_host"), node["console"])


# ---------------------------------------------------------------------------
# Subcomandos
# ---------------------------------------------------------------------------

def cmd_list(_args):
    projects = get_projects()
    templates = get_templates()
    print(f"PROYECTOS ({len(projects)})")
    print_table(["Nombre", "Estado", "ID"],
                [[p["name"], p.get("status", "?"), p["project_id"]]
                 for p in sorted(projects, key=lambda p: p["name"])])
    print()
    print(f"TEMPLATES ({len(templates)})")
    print_table(["Nombre", "Tipo", "RAM", "Template ID"],
                [[t["name"], t.get("template_type", "?"),
                  f"{template_ram(t)} MB" if template_ram(t) else "-", t["template_id"]]
                 for t in sorted(templates, key=lambda t: t["name"].lower())])


def cmd_status(args):
    project = find_project(args.project)
    require_opened(project)
    pid = project["project_id"]
    nodes = get_nodes(pid)
    links = get_links(pid)
    print(f"Proyecto: {project['name']} ({pid}) — {project['status']}")
    print()
    print(f"NODOS ({len(nodes)})")
    print_table(["Nombre", "Tipo", "Estado", "Console host", "Puerto"],
                [[n["name"], n["node_type"], n.get("status", "?"),
                  n.get("console_host") or "-", n.get("console") or "-"]
                 for n in sorted(nodes, key=lambda n: n["name"])])
    print()
    names = {n["node_id"]: n for n in nodes}

    def port_label(end):
        node = names.get(end["node_id"])
        if not node:
            return f"{end['node_id']}:{end['adapter_number']}/{end['port_number']}"
        label = end.get("label", {}).get("text")
        for port in node.get("ports", []):
            if (port.get("adapter_number") == end["adapter_number"]
                    and port.get("port_number") == end["port_number"]):
                label = port.get("short_name") or port.get("name")
        return f"{node['name']} {label or ''} (a{end['adapter_number']}/p{end['port_number']})"

    print(f"ENLACES ({len(links)})")
    print_table(["Extremo A", "Extremo B"],
                [[port_label(l["nodes"][0]), port_label(l["nodes"][1])]
                 for l in links if len(l.get("nodes", [])) == 2])


def create_project(name):
    for p in get_projects():
        if p["name"] == name:
            return p, False
    return api("POST", "/projects", {"name": name}), True


def cmd_create_project(args):
    project, created = create_project(args.name)
    if created:
        print(f"Proyecto creado: {project['name']} — {project['project_id']}")
    else:
        print(f"Ya existe: {project['name']} — {project['project_id']} (no se creó nada)")


def cmd_deploy(args):
    path = Path(args.topology)
    try:
        topo = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise LabError(f"No existe el archivo {path}") from None
    except json.JSONDecodeError as exc:
        raise LabError(f"JSON inválido en {path}: {exc}") from None

    for key in ("project_name", "nodes", "links"):
        if key not in topo:
            raise LabError(f"Falta la clave '{key}' en {path}")

    # 1) Validación previa: templates, nombres, enlaces y RAM. No se crea nada aún.
    templates = {t["name"]: t for t in get_templates()}
    node_names = set()
    total_ram, rows = 0, []
    for node in topo["nodes"]:
        name, tpl_name = node.get("name"), node.get("template")
        if not name or not tpl_name:
            raise LabError(f"Nodo sin 'name' o 'template': {node}")
        if name in node_names:
            raise LabError(f"Nombre de nodo duplicado: {name}")
        node_names.add(name)
        tpl = templates.get(tpl_name)
        if not tpl:
            raise LabError(f"El template '{tpl_name}' no existe. Disponibles: "
                           + ", ".join(sorted(templates)))
        ram = template_ram(tpl)
        total_ram += ram
        rows.append([name, tpl_name, f"{ram} MB" if ram else "-"])
    for link in topo["links"]:
        if len(link) != 6:
            raise LabError(f"Enlace mal formado (se esperan 6 campos): {link}")
        for endpoint in (link[0], link[3]):
            if endpoint not in node_names:
                raise LabError(f"El enlace {link} usa el nodo desconocido '{endpoint}'")

    print_table(["Nodo", "Template", "RAM"], rows)
    print(f"\nRAM total asignada: {total_ram} MB (límite {RAM_LIMIT_MB} MB)")
    if total_ram > RAM_LIMIT_MB:
        raise LabError(f"La topología supera el límite de RAM ({total_ram} > {RAM_LIMIT_MB} MB). "
                       "Abortado: no se creó nada.")

    # 2) Proyecto
    project, created = create_project(topo["project_name"])
    ensure_opened(project)
    pid = project["project_id"]
    print(f"\nProyecto {'creado' if created else 'existente'}: {project['name']} ({pid})")

    # 3) Nodos
    existing = {n["name"]: n for n in get_nodes(pid)}
    ids = {}
    for node in topo["nodes"]:
        name = node["name"]
        if name in existing:
            ids[name] = existing[name]["node_id"]
            print(f"  = nodo {name} ya existe, se reutiliza")
            continue
        tpl = templates[node["template"]]
        new = api("POST", f"/projects/{pid}/templates/{tpl['template_id']}",
                  {"x": int(node.get("x", 0)), "y": int(node.get("y", 0)),
                   "compute_id": "local"})
        if new["name"] != name:
            new = api("PUT", f"/projects/{pid}/nodes/{new['node_id']}", {"name": name})
        ids[name] = new["node_id"]
        print(f"  + nodo {name} ({node['template']})")

    # 4) Enlaces
    used = set()
    for link in get_links(pid):
        for end in link.get("nodes", []):
            used.add((end["node_id"], end["adapter_number"], end["port_number"]))
    for a, aa, ap, b, ba, bp in topo["links"]:
        ea, eb = (ids[a], int(aa), int(ap)), (ids[b], int(ba), int(bp))
        if ea in used or eb in used:
            print(f"  = enlace {a} a{aa}/p{ap} <-> {b} a{ba}/p{bp}: puerto ya ocupado, se omite")
            continue
        api("POST", f"/projects/{pid}/links", {"nodes": [
            {"node_id": ea[0], "adapter_number": ea[1], "port_number": ea[2]},
            {"node_id": eb[0], "adapter_number": eb[1], "port_number": eb[2]},
        ]})
        used.update({ea, eb})
        print(f"  + enlace {a} a{aa}/p{ap} <-> {b} a{ba}/p{bp}")
    print("\nDespliegue terminado. Los nodos quedan apagados: usa start-all para arrancarlos.")


def _start_stop(args, action):
    project = find_project(args.project)
    ensure_opened(project)
    pid = project["project_id"]
    api("POST", f"/projects/{pid}/nodes/{action}", {})
    target = "started" if action == "start" else "stopped"
    deadline = time.time() + 90
    while True:
        nodes = get_nodes(pid)
        pending = [n for n in nodes if n.get("status") != target]
        if not pending or time.time() > deadline:
            break
        time.sleep(2)
    print_table(["Nombre", "Tipo", "Estado"],
                [[n["name"], n["node_type"], n.get("status", "?")]
                 for n in sorted(nodes, key=lambda n: n["name"])])
    if pending:
        raise LabError("Nodos sin llegar a '" + target + "': "
                       + ", ".join(n["name"] for n in pending))
    print(f"\nTodos los nodos de '{project['name']}' están {target}.")


def cmd_start_all(args):
    _start_stop(args, "start")


def cmd_stop_all(args):
    _start_stop(args, "stop")


def cmd_run_readonly(args):
    reason = validate_readonly(args.command)
    if reason:
        raise LabError(f"Comando rechazado (no es de solo lectura): {reason}")
    project = find_project(args.project)
    require_opened(project)
    node = find_node(project["project_id"], args.node)
    with open_console(node) as con:
        prompt = con.wake()
        platform = detect_platform(node, prompt)
        command = args.command
        if platform == "cisco":
            with CiscoSession(con) as session:
                output = session.run(command, timeout=args.timeout)
        else:
            if platform == "mikrotik" and "print" in command.split() \
                    and "without-paging" not in command:
                command += " without-paging"
            output = con.run(command, timeout=args.timeout)
    print(output)


CISCO_AUDIT = [
    "show interfaces status",
    "show vlan brief",
    "show interfaces trunk",
    "show ip interface brief",
    "show etherchannel summary",
    "show spanning-tree summary",
]
MIKROTIK_AUDIT = ["/interface print without-paging", "/ip address print without-paging"]
VPCS_AUDIT = ["show ip"]


def cmd_export(args):
    project = find_project(args.project)
    require_opened(project)
    lab = Path(args.lab_dir)
    configs, evid = lab / "configs", lab / "evidencias"
    configs.mkdir(parents=True, exist_ok=True)
    evid.mkdir(parents=True, exist_ok=True)
    log_path = evid / "auditoria.log"
    generated, skipped = [], []

    nodes = sorted(get_nodes(project["project_id"]), key=lambda n: n["name"])
    with log_path.open("a", encoding="utf-8") as log:
        log.write(f"\n########## Exportación {datetime.now():%Y-%m-%d %H:%M:%S} "
                  f"| proyecto {project['name']} ##########\n")

        def record(host, node_name, command, output):
            log.write(f"\n===== {datetime.now():%Y-%m-%d %H:%M:%S} | {host} "
                      f"({node_name}) | {command} =====\n{output.rstrip()}\n")

        for node in nodes:
            if node.get("status") != "started" or node.get("console_type") != "telnet":
                skipped.append(f"{node['name']} ({node.get('status')})")
                continue
            print(f"→ {node['name']}")
            try:
                with open_console(node) as con:
                    prompt = con.wake()
                    platform = detect_platform(node, prompt)
                    host = hostname_from_prompt(prompt, node["name"])
                    if platform == "cisco":
                        with CiscoSession(con) as s:
                            if s.elevated or con.prompt.endswith("#"):
                                cfg = clean_running_config(s.run("show running-config", timeout=60))
                                out = configs / f"{host}.cfg"
                                out.write_text(cfg, encoding="utf-8")
                                generated.append(str(out))
                            for c in CISCO_AUDIT:
                                record(host, node["name"], c, s.run(c))
                    elif platform == "mikrotik":
                        rsc = con.run("/export terse", timeout=60)
                        out = configs / f"{host}.rsc"
                        out.write_text(rsc.rstrip() + "\n", encoding="utf-8")
                        generated.append(str(out))
                        for c in MIKROTIK_AUDIT:
                            record(host, node["name"], c, con.run(c))
                    else:
                        for c in VPCS_AUDIT:
                            record(host, node["name"], c, con.run(c))
            except LabError as exc:
                skipped.append(f"{node['name']} (error: {exc})")
                print(f"  ! {exc}", file=sys.stderr)
    generated.append(str(log_path))

    print("\nArchivos generados:")
    for f in generated:
        print(f"  {f}")
    if skipped:
        print("Nodos omitidos:")
        for s in skipped:
            print(f"  {s}")


# ---------------------------------------------------------------------------

def build_parser():
    p = argparse.ArgumentParser(
        prog="gns3_lab.py",
        description="Motor de laboratorio para GNS3 2.2.61 (API REST v2 + Telnet).")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="lista proyectos y templates").set_defaults(func=cmd_list)

    s = sub.add_parser("status", help="nodos y enlaces de un proyecto")
    s.add_argument("project")
    s.set_defaults(func=cmd_status)

    s = sub.add_parser("create-project", help="crea un proyecto si no existe")
    s.add_argument("name")
    s.set_defaults(func=cmd_create_project)

    s = sub.add_parser("deploy", help="despliega una topología JSON (con control de RAM)")
    s.add_argument("topology")
    s.set_defaults(func=cmd_deploy)

    s = sub.add_parser("start-all", help="arranca todos los nodos")
    s.add_argument("project")
    s.set_defaults(func=cmd_start_all)

    s = sub.add_parser("stop-all", help="detiene todos los nodos")
    s.add_argument("project")
    s.set_defaults(func=cmd_stop_all)

    s = sub.add_parser("run-readonly", help="ejecuta un comando de solo lectura por Telnet")
    s.add_argument("project")
    s.add_argument("node")
    s.add_argument("command")
    s.add_argument("--timeout", type=int, default=30)
    s.set_defaults(func=cmd_run_readonly)

    s = sub.add_parser("export", help="vuelca configs/ y evidencias/auditoria.log")
    s.add_argument("project")
    s.add_argument("lab_dir")
    s.set_defaults(func=cmd_export)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        args.func(args)
    except LabError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nInterrumpido.", file=sys.stderr)
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
