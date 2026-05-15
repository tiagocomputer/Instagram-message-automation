# webhook_server — Instagram Graph API (oficial)

Servidor FastAPI que recebe webhooks oficiais da Meta para DMs e comentários, e responde via Claude (multilíngue). É o caminho recomendado para produção em conta profissional. Coexiste com o modo `instagrapi` da raiz do projeto — escolha um dos dois para rodar.

## Por que este caminho

- Latência de 1–3s (push, não polling).
- Não viola TOS — não corre risco de banimento da conta.
- Suporta volume alto sem problema.
- Custo: token expira a cada 60 dias (renovação automatizável); precisa endpoint HTTPS público em produção.

## Visão geral do setup

```
┌──────────────────┐    webhook POST    ┌────────────────┐    Graph API call    ┌────────┐
│  Instagram/Meta  │ ──────────────────>│ webhook_server │ ───────────────────> │ Claude │
└──────────────────┘                    │   (FastAPI)    │                       └────────┘
        ▲                               └────────────────┘
        │       responde DM/comentário          │
        └───────────────────────────────────────┘
```

## Passo a passo

### 1. Pré-requisitos
- Conta IG **profissional** (Criador ou Empresarial). ✅ Você já tem.
- Conta IG **vinculada a uma Página do Facebook**. ✅ Você já tem.
- Conta de desenvolvedor em https://developers.facebook.com

### 2. Criar o App na Meta
1. https://developers.facebook.com → **My Apps → Create App**
2. Use case: **Other** → tipo: **Business**
3. No painel do app, adicione o produto **Instagram**
4. Em **App Settings → Basic**, anote:
   - **App ID** → `META_APP_ID`
   - **App Secret** (clica em "Show") → `META_APP_SECRET`

### 3. Obter o Page Access Token e o IG Business ID
A Página do Facebook é a entidade que detém as permissões da Graph API. Vamos pegar o token dela.

1. Vá em [Graph API Explorer](https://developers.facebook.com/tools/explorer/)
2. Selecione seu app no topo direito
3. Em "User or Page", troque para **User Token** com as permissões:
   - `pages_show_list`
   - `pages_manage_metadata`
   - `instagram_basic`
   - `instagram_manage_messages`
   - `instagram_manage_comments`
   - `business_management`
4. Clique **Generate Access Token** → autorize com sua conta
5. Faça uma chamada `GET /me/accounts` → resposta lista suas Páginas. Anote o `access_token` da Página correta (esse é o **page token de curta duração**)
6. Pegue o **IG Business Account ID** com:
   ```
   GET /{page-id}?fields=instagram_business_account
   ```
   → guarde o `id` retornado em `instagram_business_account` → `IG_BUSINESS_ACCOUNT_ID`

### 4. Trocar para Long-Lived Token (~60 dias)
Token de página de curta duração expira em horas. Converte para long-lived com:

```
GET https://graph.facebook.com/v21.0/oauth/access_token
    ?grant_type=fb_exchange_token
    &client_id={APP_ID}
    &client_secret={APP_SECRET}
    &fb_exchange_token={SHORT_LIVED_TOKEN}
```

O `access_token` da resposta é o **long-lived** → `META_PAGE_ACCESS_TOKEN`.

### 5. Configurar `.env`
Copie `.env.example` para `.env` na raiz do projeto e preencha:

```
META_APP_ID=...
META_APP_SECRET=...
META_VERIFY_TOKEN=qualquer-string-secreta-que-voce-inventar
META_PAGE_ACCESS_TOKEN=...
IG_BUSINESS_ACCOUNT_ID=...
ANTHROPIC_API_KEY=...
BRAND_PERSONA=...
```

### 6. Subir o servidor local
```bash
pip install -r requirements.txt
uvicorn webhook_server.app:app --host 0.0.0.0 --port 8000 --reload
```

### 7. Expor publicamente com ngrok (dev)
A Meta só aceita webhook em HTTPS público. Para dev, ngrok resolve:

```bash
# Em outro terminal
ngrok http 8000
```

Vai aparecer uma URL tipo `https://abc123.ngrok-free.app`. **Anote.**

### 8. Cadastrar o webhook no painel da Meta
1. No painel do app: **Instagram → Webhooks** (ou **Webhooks → Add Subscription → Instagram**)
2. Callback URL: `https://abc123.ngrok-free.app/webhook`
3. Verify Token: o mesmo valor que você colocou em `META_VERIFY_TOKEN`
4. Clica **Verify and Save** — a Meta faz GET no seu endpoint, o servidor devolve o challenge, dá ✅
5. Subscribe os campos:
   - `messages` (DMs)
   - `comments` (comentários em posts/Reels)
   - `mentions` (opcional)

### 9. Conectar a conta IG ao app
1. No painel do app, vai em **Instagram → API setup with Instagram login** (ou similar)
2. Adicione a conta da Página → autorize

### 10. Testar
- Manda uma DM pra sua conta IG de outro perfil → deve aparecer log no servidor em ~1-3s e resposta automática.
- Comenta num Reel → idem.

## Produção (depois)

Quando estiver pronto pra sair do ngrok:
- **Fly.io / Railway / Cloud Run** → deploy em minutos com domínio HTTPS automático.
- Atualiza a Callback URL no painel da Meta.
- Submete o app pra **App Review** da Meta (sem isso, só você consegue testar — usuários reais precisam que o app esteja em "Live" mode com permissões aprovadas).
- Configura renovação automática do `META_PAGE_ACCESS_TOKEN` (ele expira a cada ~60 dias).

## Limitações que vale saber

- **DMs:** só pode responder dentro da **janela de 24 horas** após a última mensagem do usuário (regra Messenger Platform). Para resposta automática a quem está mandando msg agora, está dentro da regra.
- **Comentários:** sem janela — pode responder qualquer comentário em mídia da conta.
- **Mensagens com mídia** (foto/áudio/sticker): este servidor processa só texto. Mensagens não-texto são ignoradas (com log).
