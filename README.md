# Instagram Message Automation

Sistema de automação que se conecta ao Instagram, escuta mensagens diretas (DMs) e comentários novos em Reels postados, e responde de forma instantânea, dinâmica e inteligente — detectando automaticamente o idioma de cada mensagem e respondendo no mesmo idioma.

## Como funciona

- **Login no Instagram** via `instagrapi` (sessão persistida em disco para evitar logins repetidos).
- **DM Listener:** consulta a inbox em intervalos curtos (~5s) e responde a cada mensagem nova que ainda não foi respondida.
- **Reels Listener:** monitora os Reels mais recentes da conta autenticada e responde os comentários novos.
- **Responder com IA:** usa o Claude (Anthropic API) para gerar respostas naturais e contextuais. O Claude é nativamente multilíngue — a detecção de idioma e a resposta no mesmo idioma acontecem em uma única chamada, sem dependência de bibliotecas extras.
- **Anti-duplicação:** mantém em disco um registro dos IDs já respondidos, então mensagens/comentários nunca são respondidos duas vezes mesmo após reinício.

## Instalação

```bash
pip install -r requirements.txt
cp .env.example .env
# Edite o .env com suas credenciais
```

## Configuração (.env)

```
IG_USERNAME=seu_usuario
IG_PASSWORD=sua_senha
ANTHROPIC_API_KEY=sk-ant-...

# Opcionais
BRAND_PERSONA=Sou o assistente da loja XYZ. Falo de forma simpática e direta.
DM_POLL_INTERVAL=5
REELS_POLL_INTERVAL=30
REELS_TO_MONITOR=10
```

## Uso

```bash
python main.py
```

Por padrão, o programa roda DM listener e Reels listener concorrentemente. Use as flags para rodar apenas um:

```bash
python main.py --dm-only
python main.py --reels-only
```

## Dois modos disponíveis

O projeto tem **duas implementações** que você pode rodar — não rode as duas ao mesmo tempo na mesma conta.

| Modo | Diretório | Quando usar |
|---|---|---|
| **instagrapi (polling)** | `src/` + `main.py` | Setup rápido, dev, teste. Funciona em qualquer conta. Não-oficial. |
| **Graph API (webhooks)** | `webhook_server/` | **Recomendado para produção em conta profissional.** Oficial Meta, sem risco de ban, latência ~1s. Setup mais trabalhoso. Veja [webhook_server/README.md](webhook_server/README.md). |

## Estrutura

```
.
├── main.py                    # Entry point do modo instagrapi
├── config.py                  # Config compartilhada
├── requirements.txt
├── src/                       # Modo instagrapi (polling)
│   ├── instagram_client.py    # Login + sessão persistida
│   ├── dm_listener.py         # Loop que escuta DMs
│   ├── reels_listener.py      # Loop que escuta comentários em Reels
│   ├── responder.py           # Geração de resposta via Claude (multilíngue) — compartilhado
│   └── seen_store.py          # Anti-duplicação — compartilhado
├── webhook_server/            # Modo Graph API oficial
│   ├── app.py                 # FastAPI app (GET/POST /webhook)
│   ├── config.py
│   ├── signature.py           # Validação HMAC-SHA256 da Meta
│   ├── graph_client.py        # Wrapper async da Graph API
│   ├── processor.py           # Roteia DMs vs comentários, chama o Responder
│   └── README.md              # Setup passo-a-passo da Meta
└── data/                       # Sessão IG + registros de IDs (criado em runtime)
```

### Rodar o modo Graph API (resumo)

```bash
uvicorn webhook_server.app:app --host 0.0.0.0 --port 8000 --reload
# em outro terminal:
ngrok http 8000
```

Veja [webhook_server/README.md](webhook_server/README.md) para o setup completo do App na Meta, tokens e cadastro do webhook.

## Avisos

- Use uma conta dedicada para automação. O Instagram pode aplicar limites ou bloqueios em contas que automatizam ações de forma agressiva — os intervalos padrão são conservadores por isso.
- Mantenha o `.env` fora do controle de versão (já está no `.gitignore`).
