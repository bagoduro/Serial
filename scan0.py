#!/usr/bin/env python3
import socket
import hashlib
import datetime
import base64
import random
import threading
import time
import os
import sys
from queue import Queue, Empty
from tqdm import tqdm

try:
    import xmltodict
except ImportError:
    print("Erro: Instale a biblioteca xmltodict: pip install xmltodict")
    sys.exit(1)

# ===================== CONFIGURAÇÕES =====================
SERVIDOR_PRINCIPAL = "www.easy4ipcloud.com"
PORTA_PRINCIPAL = 8800
USUARIO_WSSE = "cba1b29e32cb17aa46b8ff9e73c7f40b"
CHAVE_WSSE = "996103384cdf19179e19243e959bbf8b"
TIMEOUT = 2.2
ARQUIVO_SAIDA = "encontrados.txt"

cseq_lock = threading.Lock()
CSEQ = 0
skip_event = threading.Event()

class ClienteUDP:
    def __init__(self, host, porta):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.settimeout(TIMEOUT)
        self.host = host
        self.porta = porta

    def enviar_requisicao(self, path):
        global CSEQ
        with cseq_lock:
            CSEQ += 1
            cseq = CSEQ

        nonce = random.randrange(2**32)
        agora = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        pwd = f"{nonce}{agora}DHP2P:{USUARIO_WSSE}:{CHAVE_WSSE}"
        digest = base64.b64encode(hashlib.sha1(pwd.encode()).digest()).decode()

        req = f"DHGET {path} HTTP/1.1\r\nCSeq: {cseq}\r\n"
        req += f'Authorization: WSSE profile="UsernameToken"\r\n'
        req += f'X-WSSE: UsernameToken Username="{USUARIO_WSSE}", '
        req += f'PasswordDigest="{digest}", Nonce="{nonce}", Created="{agora}"\r\n\r\n'

        try:
            self.sock.sendto(req.encode(), (self.host, self.porta))
            dados, _ = self.sock.recvfrom(4096)
            return dados.decode('utf-8', errors='ignore')
        except:
            return None

    def close(self):
        self.sock.close()

def testar_serial(serial: str) -> bool:
    try:
        udp1 = ClienteUDP(SERVIDOR_PRINCIPAL, PORTA_PRINCIPAL)
        resp = udp1.enviar_requisicao(f"/online/p2psrv/{serial}")
        udp1.close()
        if not resp or "200 OK" not in resp: return False

        corpo = resp.split("\r\n\r\n", 1)[1]
        dados = xmltodict.parse(corpo)
        srv_info = dados.get("body", {}).get("US")
        if not srv_info: return False
        
        ip_p2p, porta_p2p = str(srv_info).split(":")
        udp2 = ClienteUDP(ip_p2p, int(porta_p2p))
        resp_final = udp2.enviar_requisicao(f"/probe/device/{serial}")
        udp2.close()
        return bool(resp_final and "200 OK" in resp_final)
    except:
        return False

def worker(fila, pbar, trava, delay):
    while not skip_event.is_set():
        try:
            serial = fila.get_nowait()
        except Empty:
            break
            
        if testar_serial(serial):
            with trava:
                tqdm.write(f"[!] ENCONTRADO: {serial}")
                with open(ARQUIVO_SAIDA, "a") as f:
                    f.write(f"{serial}\n")
        
        pbar.update(1)
        fila.task_done()
        if delay > 0: time.sleep(delay)

def monitor_input():
    while True:
        cmd = input().strip().lower()
        if cmd == 'q':
            skip_event.set()

def main():
    print("=== MULTI-SCANNER DAHUA P2P (FIXED) ===")
    print("Cole os prefixos abaixo. Digite 'FIM' para iniciar.\n")

    prefixos = []
    while True:
        linha = input().strip().upper()
        if linha == 'FIM': break
        if linha: prefixos.append(linha)

    if not prefixos: return

    threads_n = int(input("Threads (padrão 300): ") or "300")
    delay = float(input("Delay (padrão 0.05): ") or "0.05")

    threading.Thread(target=monitor_input, daemon=True).start()
    trava = threading.Lock()

    for pref in prefixos:
        skip_event.clear()
        print(f"\n[*] Escaneando: {pref} (00001-09999)")
        print("[Aperte 'q' + Enter para PULAR]")

        fila = Queue()
        for i in range(1, 10000):
            fila.put(f"{pref}{i:05d}")

        pbar = tqdm(total=9999, desc=f"Prefixo {pref}", unit="sn")
        
        pool = []
        for _ in range(threads_n):
            t = threading.Thread(target=worker, args=(fila, pbar, trava, delay), daemon=True)
            t.start()
            pool.append(t)

        # Loop de espera inteligente
        while any(t.is_alive() for t in pool):
            if skip_event.is_set():
                # Esvazia a fila para as threads saírem do loop
                while not fila.empty():
                    try:
                        fila.get_nowait()
                        fila.task_done()
                    except Empty: break
                break
            time.sleep(0.2)

        # Finaliza threads do prefixo atual
        for t in pool:
            t.join(timeout=0.1)
        pbar.close()
        
        if skip_event.is_set():
            print(f"\n[>>>] Prefixo {pref} pulado com sucesso.")
            time.sleep(0.5)

    print(f"\n✅ Todos os prefixos processados. Resultados em {ARQUIVO_SAIDA}")

if __name__ == "__main__":
    main()
