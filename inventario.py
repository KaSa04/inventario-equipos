# INVENTARIO Y REVISIÓN DE SEGURIDAD DE EQUIPOS

import csv
import datetime
import getpass
import os
import platform
import socket
import subprocess
import psutil
from html import escape

def obtener_ip():
    """ Devuelve la ip local del equipo. """
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80)) 
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "No fue posible obtener la ip."

def obtener_inventario():
    """ Reúne los datos básicos del equipo. """
    disco = psutil.disk_usage(os.path.abspath(os.sep))
    return{
        "fecha": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "equipo": socket.gethostname(),
        "usuario": getpass.getuser(),
        "sistema": f"{platform.system()} {platform.release()}",
        "version": platform.version(),
        "ip": obtener_ip(),
    }

def ejecutar_powershell(comando):
    """ Ejecuta un comando de PowerShell y devuelve su salida como texto (None si falla). """
    try:
        resultado = subprocess.run(
            ["powershell", "-NoProfile", "-Command", comando],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if resultado.returncode != 0:
            return None
        return resultado.stdout.strip()
    except Exception:
        return None

def resultado(control, estado, detalle):
    return {"control": control, "estado": estado, "detalle": detalle}

def revisar_firewall():
    control = "Firewall de Windows activo"
    salida = ejecutar_powershell(
        "(Get-NetFirewallProfile | Where-Object { $_.Enabled -eq 'False' } | Measure-Object).Count"
    )
    if salida is None:
        return resultado(control, "No verificado", "No se pudo consultar el firewall")
    if salida == "0":
        return resultado(control, "Cumple", "Los perfiles del firewall están activos")
    return resultado(control, "No cumple", f"{salida} perfil(es) con el firewall desactivado")

def revisar_antivirus():
    control = "Protección en tiempo real (Windows Defender)"
    salida = ejecutar_powershell("(Get-MpComputerStatus).RealTimeProtectionEnabled")
    if salida is None:
        return resultado(control, "No verificado", "No se pudo consultar (puede haber otro antivirus)")
    if salida.lower() == "true":
        return resultado(control, "Cumple", "Protección en tiempo real activa")
    return resultado(control, "No cumple", "Protección en tiempo real desactivada")

def revisar_bitlocker():
    control = "Cifrado de disco (BitLocker)"
    salida = ejecutar_powershell("(Get-BitLockerVolume -MountPoint 'C:').ProtectionStatus")
    if salida is None:
        return resultado(control, "No verificado", "Requiere ejecutar como administrador o no está disponible")
    if salida.lower() in ("on", "1"):
        return resultado(control, "Cumple", "BitLocker activo en C:")
    return resultado(control, "No cumple", "BitLocker no está activo en C:")

def revisar_actualizaciones(dias_maximo=60):
    control = f"Actualizaciones recientes (últimos {dias_maximo} días)"
    salida = ejecutar_powershell(
        "$h = Get-HotFix | Where-Object { $_.InstalledOn } | "
        "Sort-Object InstalledOn -Descending | Select-Object -First 1; "
        "if ($h) { $h.InstalledOn.ToString('yyyy-MM-dd') }"
    )
    if not salida:
        return resultado(control, "No verificado", "No se encontró la fecha de la última actualización")
    try:
        fecha = datetime.datetime.strptime(salida, "%Y-%m-%d")
    except ValueError:
        return resultado(control, "No verificado", f"Formato de fecha inesperado: {salida}")
    dias = (datetime.datetime.now() - fecha).days
    if dias <= dias_maximo:
        return resultado(control, "Cumple", f"Última actualización hace {dias} días ({salida})")
    return resultado(control, "No cumple", f"Última actualización hace {dias} días ({salida})")

ESTILO = (
    "body{font-family:Arial,sans-serif;margin:2rem} "
    "table{border-collapse:collapse;margin-bottom:2rem} "
    "th,td{border:1px solid #ccc;padding:6px 12px;text-align:left} "
    ".ok{background:#d4edda} .mal{background:#f8d7da} .nd{background:#fff3cd}"
)

COLUMNAS = ["firewall", "antivirus", "bitlocker", "actualizaciones"]

def guardar_csv(inventario, resultados, ruta):
    """ Agrega una fila al CSV (una por cada ejecución) con clumnas fijas. """
    fila = dict(inventario)
    for nombre, r in zip(COLUMNAS, resultados):
        fila[nombre] = r["estado"]
    campos = list(inventario.keys()) + COLUMNAS
    existe = os.path.exists(ruta)
    with open(ruta, "a", newline="", encoding="utf-8-sig") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=campos)
        if not existe:
            escritor.writeheader()
        escritor.writerow(fila)

def generar_html(inventario, resultados, ruta):
    """ Crea un reporte HTML con el inventario y los resultados. """
    filas_inv = "".join(
        f"<tr><th>{escape(str(k))}</th><td>{escape(str(v))}</td></tr>"
        for k, v in inventario.items()
    )
    filas_seg = ""
    for r in resultados:
        clase = {"Cumple": "ok", "No cumple": "mal"}.get(r["estado"], "nd")
        filas_seg += (
            f"<tr><td>{escape(r['control'])}</td>"
            f"<td class='{clase}'>{escape(r['estado'])}</td>"
            f"<td>{escape(r['detalle'])}</td></tr>"
        )
    cumplen = sum(1 for r in resultados if r["estado"] == "Cumple")
    html = (
        "<!DOCTYPE html><html><head><meta charset='utf-8'>"
        f"<title>Reporte de {escape(inventario['equipo'])}</title>"
        f"<style>{ESTILO}</style></head><body>"
        f"<h1>Reporte del equipo {escape(inventario['equipo'])}</h1>"
        "<h2>Inventario</h2>"
        f"<table>{filas_inv}</table>"
        f"<h2>Revisión de seguridad ({cumplen} de {len(resultados)} cumplen)</h2>"
        "<table><tr><th>Control</th><th>Estado</th><th>Detalle</th></tr>"
        f"{filas_seg}</table></body></html>"
    )
    with open(ruta, "w", encoding="utf-8") as archivo:
        archivo.write(html)

def main():
    os.makedirs("reportes", exist_ok=True)
    inventario = obtener_inventario()
    resultados = [
        revisar_firewall(),
        revisar_antivirus(),
        revisar_bitlocker(),
        revisar_actualizaciones(),
    ]
    guardar_csv(inventario, resultados, os.path.join("reportes", "inventario.csv"))
    ruta_html = os.path.join("reportes", f"reporte_{inventario['equipo']}.html")
    generar_html(inventario, resultados, ruta_html)

    for r in resultados:
        print(f"[{r['estado']}] {r['control']}: {r['detalle']}")
    print(f"\nReporte generado en: {ruta_html}")


if __name__ == "__main__":
    main()