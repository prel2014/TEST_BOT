from mcp.server.fastmcp import FastMCP
import os
import shutil
import subprocess
import platform
import datetime
import glob as glob_module
import psutil

mcp = FastMCP()


# ── Sistema de archivos ──────────────────────────────────────────────

@mcp.tool()
def list_files(uri: str) -> list[str]:
    """Lista los archivos y carpetas en un directorio."""
    return os.listdir(uri)


@mcp.tool()
def read_file(path: str) -> str:
    """Lee y devuelve el contenido de un archivo de texto."""
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


@mcp.tool()
def write_file(path: str, content: str) -> str:
    """Escribe contenido en un archivo. Lo crea si no existe, lo sobreescribe si existe."""
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    return f"Archivo escrito: {path}"


@mcp.tool()
def file_info(path: str) -> dict:
    """Devuelve metadatos de un archivo: tamaño, fechas de creación y modificación, tipo."""
    stat = os.stat(path)
    return {
        "nombre": os.path.basename(path),
        "ruta": os.path.abspath(path),
        "tamaño_bytes": stat.st_size,
        "es_directorio": os.path.isdir(path),
        "creado": datetime.datetime.fromtimestamp(stat.st_ctime).isoformat(),
        "modificado": datetime.datetime.fromtimestamp(stat.st_mtime).isoformat(),
    }


@mcp.tool()
def search_files(directory: str, pattern: str) -> list[str]:
    """Busca archivos recursivamente por patrón glob (ej: '*.txt', '**/*.py')."""
    results = glob_module.glob(os.path.join(directory, pattern), recursive=True)
    return results[:100]  # limitar a 100 resultados


@mcp.tool()
def create_directory(path: str) -> str:
    """Crea un directorio (y subdirectorios intermedios si es necesario)."""
    os.makedirs(path, exist_ok=True)
    return f"Directorio creado: {path}"


@mcp.tool()
def move_file(source: str, destination: str) -> str:
    """Mueve o renombra un archivo o carpeta."""
    shutil.move(source, destination)
    return f"Movido: {source} → {destination}"


@mcp.tool()
def copy_file(source: str, destination: str) -> str:
    """Copia un archivo a otra ubicación."""
    if os.path.isdir(source):
        shutil.copytree(source, destination)
    else:
        shutil.copy2(source, destination)
    return f"Copiado: {source} → {destination}"


@mcp.tool()
def delete_file(path: str) -> str:
    """Elimina un archivo o carpeta (la carpeta debe estar vacía)."""
    if os.path.isdir(path):
        os.rmdir(path)
    else:
        os.remove(path)
    return f"Eliminado: {path}"


# ── Sistema ───────────────────────────────────────────────────────────

@mcp.tool()
def get_system_info() -> dict:
    """Devuelve información del sistema: OS, CPU, RAM, disco."""
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    return {
        "os": f"{platform.system()} {platform.release()}",
        "arquitectura": platform.machine(),
        "procesador": platform.processor(),
        "cpu_nucleos": psutil.cpu_count(logical=False),
        "cpu_hilos": psutil.cpu_count(logical=True),
        "cpu_uso_pct": psutil.cpu_percent(interval=0.5),
        "ram_total_gb": round(mem.total / (1024**3), 2),
        "ram_usada_gb": round(mem.used / (1024**3), 2),
        "ram_uso_pct": mem.percent,
        "disco_total_gb": round(disk.total / (1024**3), 2),
        "disco_usado_gb": round(disk.used / (1024**3), 2),
        "disco_uso_pct": disk.percent,
    }


@mcp.tool()
def get_datetime() -> str:
    """Devuelve la fecha y hora actual del sistema."""
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@mcp.tool()
def list_processes(top_n: int = 10) -> list[dict]:
    """Lista los procesos que más CPU o RAM consumen."""
    procs = []
    for p in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent"]):
        try:
            info = p.info
            procs.append(info)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    procs.sort(key=lambda x: x.get("memory_percent") or 0, reverse=True)
    return procs[:top_n]


# ── Utilidades ────────────────────────────────────────────────────────

@mcp.tool()
def run_command(command: str) -> dict:
    """Ejecuta un comando en la terminal y devuelve stdout y stderr."""
    result = subprocess.run(
        command, shell=True, capture_output=True, text=True, timeout=30
    )
    return {
        "stdout": result.stdout,
        "stderr": result.stderr,
        "codigo_retorno": result.returncode,
    }


@mcp.tool()
def open_file(path: str) -> str:
    """Abre un archivo o URL con la aplicación predeterminada del sistema."""
    os.startfile(path)
    return f"Abierto: {path}"


@mcp.tool()
def calculate(expression: str) -> str:
    """Evalúa una expresión matemática (ej: '2**10', 'sqrt(144)', '15 * 3.5')."""
    import math
    allowed = {k: getattr(math, k) for k in dir(math) if not k.startswith("_")}
    allowed.update({"abs": abs, "round": round, "min": min, "max": max})
    result = eval(expression, {"__builtins__": {}}, allowed)
    return str(result)


if __name__ == "__main__":
    mcp.run(transport="sse")
