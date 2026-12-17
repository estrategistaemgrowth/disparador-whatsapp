# Disparador de WhatsApp (Evolution API)

Envia mensagem personalizada para uma lista em Excel pelo WhatsApp, usando a [Evolution API](https://github.com/EvolutionAPI/evolution-api). Feito para pequena empresa que precisa avisar a própria base de clientes (cobrança, lembrete, confirmação, aviso de evento) e não tem verba para ferramenta paga.

## Antes de usar, leia

- **Só para quem autorizou receber.** Mandar mensagem para quem não pediu fere a LGPD e é o caminho mais rápido para ter o número denunciado.
- **A Evolution API não é a API oficial do WhatsApp.** O número pode ser restringido ou banido. Use um número que você possa perder e nunca o seu pessoal.
- **Comece devagar.** O padrão espera de 15 a 40 segundos entre mensagens. Em número novo, faça poucos envios por dia e aumente aos poucos.
- **Ofereça saída.** Inclua no texto algo como "responda SAIR para não receber mais" e tire essas pessoas da planilha.

Para volume alto ou mensagem de marketing para quem não é cliente, use a API oficial do WhatsApp Business.

## Como funciona

1. Lê a planilha e pula quem já está marcado como `enviado`.
2. Monta o texto de `mensagem.txt` trocando `{{coluna}}` pelo valor da linha (`{{nome}}`, `{{vencimento}}`, qualquer coluna).
3. Arruma o telefone (tira máscara e põe o 55).
4. Envia, espera um intervalo aleatório e grava o status na planilha a cada envio. Se cair no meio, é só rodar de novo: continua de onde parou sem repetir quem já recebeu.

## Instalar

Precisa de Python 3.10+ e de uma instância da Evolution API conectada ao seu número.

```bash
git clone https://github.com/estrategistaemgrowth/disparador-whatsapp.git
cd disparador-whatsapp
pip install -r requirements.txt
cp .env.example .env        # URL, instância e chave da sua Evolution API
```

Coloque a planilha na pasta (`contatos.xlsx`, com uma coluna `telefone`), edite `mensagem.txt` e rode:

```bash
python disparador.py
```

## Planilha de exemplo

| nome | telefone | mensagem |
|---|---|---|
| Maria | (11) 99999-0000 | Seu pedido saiu para entrega hoje. |

O script cria a coluna `status_envio` com `enviado`, `numero_invalido` ou o erro de cada linha. Planilhas (`.xlsx`, `.csv`) e o `.env` estão no `.gitignore`, então dados de contato não sobem para o Git por acidente.

## Configuração (`.env`)

| Variável | Padrão | Para quê |
|---|---|---|
| `EVOLUTION_URL` | `http://localhost:8080` | Endereço da sua Evolution API |
| `EVOLUTION_INSTANCE` | `minha-instancia` | Nome da instância conectada |
| `EVOLUTION_API_KEY` | | Chave da API |
| `PLANILHA` / `ABA` | `contatos.xlsx` / `0` | Arquivo e aba |
| `COLUNA_TELEFONE` / `COLUNA_STATUS` | `telefone` / `status_envio` | Nomes das colunas |
| `DELAY_MIN` / `DELAY_MAX` | `15` / `40` | Intervalo entre mensagens, em segundos |
| `ARQUIVO_MENSAGEM` | `mensagem.txt` | Template da mensagem |

## Quer isso integrado ao seu CRM?

Eu estruturo o comercial de empresas e coloco agentes de IA para trabalhar no time, incluindo atendimento e régua de WhatsApp automatizada.

- Site: [estrategistaemgrowth.com](https://estrategistaemgrowth.com/)
- LinkedIn: [linkedin.com/in/estrategistaemgrowth](https://www.linkedin.com/in/estrategistaemgrowth)
- Instagram: [@estrategistaemgrowth](https://www.instagram.com/estrategistaemgrowth/)

## Licença

MIT. O uso é de responsabilidade de quem envia as mensagens.
