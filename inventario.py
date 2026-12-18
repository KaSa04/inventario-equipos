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

if __name__ == "__main__":
    for clave, valor in obtener_inventario().items():
        print(f"{clave}: {valor}")