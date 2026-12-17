"""
Disparador de WhatsApp via Evolution API
Lê planilha Excel e envia mensagens personalizadas.

Instalar dependências:
    pip install pandas openpyxl requests python-dotenv

Configurar:
    Copie .env.example para .env e preencha os dados.
    Edite mensagem.txt com o template da sua mensagem.
    Use {{nome_coluna}} para inserir campos da planilha.
"""

import pandas as pd
import requests
import time
import os
import re
import random
import sys
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# Console do Windows (cp1252) não imprime ✓/✗: troca o caractere em vez de derrubar o script
# no meio do envio, o que deixaria a planilha sem o "enviado" e causaria reenvio.
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(errors="replace")

# ──────────────────────────────────────────
# CONFIGURAÇÕES (ou use .env)
# ──────────────────────────────────────────
EVOLUTION_URL      = os.getenv("EVOLUTION_URL",      "http://localhost:8080")
EVOLUTION_INSTANCE = os.getenv("EVOLUTION_INSTANCE", "minha-instancia")
EVOLUTION_API_KEY  = os.getenv("EVOLUTION_API_KEY",  "COLOQUE_SUA_CHAVE_AQUI")

PLANILHA           = os.getenv("PLANILHA",           "contatos.xlsx")
ABA                = os.getenv("ABA",                "0")          # nome ou índice da aba
COLUNA_TELEFONE    = os.getenv("COLUNA_TELEFONE",    "telefone")   # coluna com o número
COLUNA_STATUS      = os.getenv("COLUNA_STATUS",      "status_envio")

DELAY_MIN          = int(os.getenv("DELAY_MIN",      "15"))   # segundos mínimos entre envios
DELAY_MAX          = int(os.getenv("DELAY_MAX",      "40"))   # segundos máximos entre envios

ARQUIVO_MENSAGEM   = os.getenv("ARQUIVO_MENSAGEM",   "mensagem.txt")
# ──────────────────────────────────────────


def formatar_numero(num: str) -> str | None:
    """Remove formatação e garante DDI 55 (Brasil)."""
    digitos = re.sub(r"\D", "", str(num))
    if not digitos:
        return None
    # Remove DDI duplicado
    if digitos.startswith("55") and len(digitos) >= 12:
        return digitos
    if len(digitos) == 11 or len(digitos) == 10:
        return "55" + digitos
    if len(digitos) == 13 and digitos.startswith("55"):
        return digitos
    return "55" + digitos


def carregar_template() -> str:
    if not os.path.exists(ARQUIVO_MENSAGEM):
        print(f"[ERRO] Arquivo '{ARQUIVO_MENSAGEM}' não encontrado.")
        print("       Crie o arquivo mensagem.txt com o texto da mensagem.")
        sys.exit(1)
    with open(ARQUIVO_MENSAGEM, "r", encoding="utf-8") as f:
        return f.read()


def montar_mensagem(template: str, linha: dict) -> str:
    msg = template
    for coluna, valor in linha.items():
        placeholder = "{{" + str(coluna) + "}}"
        msg = msg.replace(placeholder, str(valor) if pd.notna(valor) else "")
    return msg.strip()


def enviar_mensagem(numero: str, texto: str) -> tuple[bool, str]:
    url = f"{EVOLUTION_URL.rstrip('/')}/message/sendText/{EVOLUTION_INSTANCE}"
    headers = {
        "apikey": EVOLUTION_API_KEY,
        "Content-Type": "application/json",
    }
    payload = {
        "number": numero,
        "text": texto,
        "delay": 1200,
    }
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=20)
        if resp.status_code in (200, 201):
            return True, "ok"
        return False, f"HTTP {resp.status_code}: {resp.text[:120]}"
    except requests.exceptions.ConnectionError:
        return False, "Sem conexão com a Evolution API — verifique a URL e se a instância está conectada."
    except requests.exceptions.Timeout:
        return False, "Timeout na requisição."
    except Exception as exc:
        return False, str(exc)


def salvar_planilha(df: pd.DataFrame, caminho: str) -> None:
    df.to_excel(caminho, index=False)


def main() -> None:
    print("=" * 55)
    print("  DISPARADOR WHATSAPP — Evolution API")
    print("=" * 55)

    # ── Carregar planilha ──
    if not os.path.exists(PLANILHA):
        print(f"[ERRO] Planilha '{PLANILHA}' não encontrada.")
        print("       Copie seu arquivo Excel para esta pasta e ajuste PLANILHA no .env")
        sys.exit(1)

    aba = int(ABA) if ABA.isdigit() else ABA
    df = pd.read_excel(PLANILHA, sheet_name=aba, dtype=str)

    # Garante coluna de status
    if COLUNA_STATUS not in df.columns:
        df[COLUNA_STATUS] = ""

    if COLUNA_TELEFONE not in df.columns:
        print(f"[ERRO] Coluna '{COLUNA_TELEFONE}' não encontrada na planilha.")
        print(f"       Colunas disponíveis: {list(df.columns)}")
        sys.exit(1)

    # ── Carregar template ──
    template = carregar_template()

    # ── Filtrar pendentes ──
    pendentes = df[df[COLUNA_STATUS].str.strip().str.lower() != "enviado"].copy()
    total = len(pendentes)

    if total == 0:
        print("Nenhum contato pendente. Todos já foram enviados.")
        return

    print(f"\nPlanilha carregada: {len(df)} contatos | {total} pendentes\n")

    # ── Disparar ──
    enviados = 0
    erros = 0

    for idx, row in pendentes.iterrows():
        numero_raw = row[COLUNA_TELEFONE]
        numero = formatar_numero(numero_raw)

        if not numero:
            print(f"  [{idx+1}] PULADO — número inválido: {numero_raw}")
            df.at[idx, COLUNA_STATUS] = "numero_invalido"
            continue

        linha_dict = row.to_dict()
        mensagem = montar_mensagem(template, linha_dict)

        print(f"  [{enviados + erros + 1}/{total}] Enviando para {numero}...", end=" ", flush=True)

        ok, detalhe = enviar_mensagem(numero, mensagem)

        if ok:
            df.at[idx, COLUNA_STATUS] = "enviado"
            enviados += 1
            print(f"✓ enviado")
        else:
            df.at[idx, COLUNA_STATUS] = f"erro: {detalhe}"
            erros += 1
            print(f"✗ ERRO — {detalhe}")

        # Salva após cada envio (não perde progresso)
        salvar_planilha(df, PLANILHA)

        # Delay entre envios (exceto no último)
        if enviados + erros < total:
            espera = random.randint(DELAY_MIN, DELAY_MAX)
            print(f"         aguardando {espera}s...", end="\r")
            time.sleep(espera)

    # Garante o status dos pulados (número inválido) mesmo sem envio depois deles
    salvar_planilha(df, PLANILHA)

    # ── Resumo ──
    print("\n" + "=" * 55)
    print(f"  CONCLUÍDO em {datetime.now().strftime('%H:%M:%S')}")
    print(f"  ✓ Enviados : {enviados}")
    print(f"  ✗ Erros    : {erros}")
    print(f"  Planilha atualizada: {PLANILHA}")
    print("=" * 55)


if __name__ == "__main__":
    main()
