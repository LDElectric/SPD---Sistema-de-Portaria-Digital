import socket
from datetime import datetime

def validar_cpf(cpf: str) -> bool:
    cpf = ''.join(filter(str.isdigit, cpf))
    if len(cpf) != 11 or cpf == cpf[0] * 11:
        return False
    try:
        soma = sum(int(cpf[i]) * (10 - i) for i in range(9))
        dig1 = (soma * 10) % 11
        if dig1 == 10: dig1 = 0
        if int(cpf[9]) != dig1: return False
        soma = sum(int(cpf[i]) * (11 - i) for i in range(10))
        dig2 = (soma * 10) % 11
        if dig2 == 10: dig2 = 0
        return int(cpf[10]) == dig2
    except (ValueError, IndexError):
        return False

def iso_to_display(iso_dt: str) -> str:
    if not iso_dt: return ""
    try:
        return datetime.fromisoformat(iso_dt).strftime("%d/%m/%Y %H:%M")
    except (ValueError, TypeError):
        return iso_dt

def now_iso() -> str:
    return datetime.now().isoformat(timespec='seconds')

def get_lan_ip():
    """Tenta obter o IP local da máquina que está na rede LAN."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "IP_LOCAL_DA_MAQUINA"



def calcular_permanencia(entrada_iso: str, saida_iso: str) -> str:
    if not entrada_iso or not saida_iso:
        return ""
    try:
        entrada = datetime.fromisoformat(entrada_iso)
        saida = datetime.fromisoformat(saida_iso)
        diferenca = saida - entrada
        total_segundos = int(diferenca.total_seconds())

        horas = total_segundos // 3600
        minutos = (total_segundos % 3600) // 60
        segundos = total_segundos % 60

        return f"{horas:02d}h {minutos:02d}m {segundos:02d}s"
    except (ValueError, TypeError):
        return ""

