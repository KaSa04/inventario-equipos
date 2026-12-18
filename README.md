# Inventario y revisión de seguridad de equipos

## Qué hace
Genera el inventario básico de un equipo Windows (fecha, equipo, usuario, sistema, versión, e IP) y revisa 4 controles de seguridad (firewall, antivirus, BitLocker y actualizaciones), exportando los resultados a un archivo **CSV** y a un **reporte HTML**.

## Por qué lo hice
Proyecto de práctica para reforzar habilidades en soporte TI y ciberseguridad.

## Controles que revisa

| Control | Cómo lo revisa | Criterio |
|---|---|---|
| Firewall | `Get-NetFirewallProfile` | Cumple si todos los perfiles están activos |
| Antivirus | `Get-MpComputerStatus` | Cumple si la protección en tiempo real está activa |
| BitLocker | `Get-BitLockerVolume` | Cumple si la protección de `C:` está activa |
| Actualizaciones | `Get-HotFix` | Cumple si la última es de hace 60 días o menos |

## Cómo usarlo

1. Instalar dependencias:
```powershell
pip install -r requirements.txt
```

2. Ejecutar el script:
```powershell
python inventario.py
```

> **Nota:** Para consultar BitLocker con `Get-BitLockerVolume`, es necesario ejecutar la consola de PowerShell con permisos de administrador.

## Ejemplo de reporte
Captura de una corrida de prueba anonimizada (sin nombre de equipo, usuario ni IP):

![Reporte de ejemplo](capturas/reporte-ejemplo.png)

## Limitaciones
- Solo funciona en Windows.
- Solo lee información; no modifica la configuración del equipo.
- Si el equipo usa otro antivirus distinto a Windows Defender, ese control puede salir como "No verificado".
- `Get-HotFix` no siempre lista todas las actualizaciones acumulativas en versiones recientes de Windows.
- BitLocker no está disponible en todas las ediciones de Windows.

## Qué aprendí / ideas para mejorarlo
- Aprendí que no es lo mismo que un equipo "no cumpla" con una configuración a que yo no haya logrado revisarla. Por ejemplo, con BitLocker: "No cumple" significa que no está activo, y "No verificado" significa que no pude consultarlo (por ejemplo, por no ejecutar como administrador).
- La privacidad es importante: los reportes incluyen el nombre del equipo, el usuario y la IP, así que no los subí a GitHub y taché esos datos en la captura de ejemplo.
- **Próximas mejoras:**
    - Agregar fecha/hora al nombre del HTML para conservar historial.
    - Mejorar la revisión de actualizaciones, porque `Get-HotFix` no siempre muestra todas.
    - Revisar si BitLocker está activo sin necesidad de ser administrador.
    - Cómo recolectar datos de varios equipos y juntarlos en un solo lugar.