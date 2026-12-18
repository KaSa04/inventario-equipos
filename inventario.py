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
        "sistema": f"{platform.system()} {platform.release}",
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

if __name__ == "__main__":
    for r in [revisar_firewall(), revisar_antivirus(), revisar_bitlocker(), revisar_actualizaciones()]:
        print(r)