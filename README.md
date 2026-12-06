# Drive Play

Player de vídeo para reproduzir arquivos armazenados no **Google Drive**, com API backend em Python (FastAPI) e frontend simples em HTML/JS.

## Estrutura

```
api/main.py        # FastAPI: auth OAuth2, listagem de vídeos, proxy de streaming
api/requirements.txt
web/index.html     # Player HTML5 + lista de arquivos
client_secrets.json # (você cria) credenciais OAuth do Google Cloud Console
token.json         # (gerado após login) tokens do usuário
```

## Como usar

### 1. Credenciais OAuth do Google

1. Acesse o [Google Cloud Console](https://console.cloud.google.com/).
2. Crie um projeto e ative a **Google Drive API**.
3. Vá em **APIs e Serviços > Credenciais** e crie um **ID do cliente OAuth 2.0** (tipo aplicativo da web).
4. Adicione o URI de redirecionamento: `http://seu-servidor:8000/auth/callback`.
5. Baixe o JSON e salve como `api/client_secrets.json`.

### 2. Rodar a API

```bash
cd api
pip install -r requirements.txt
export GOOGLE_CLIENT_SECRETS=client_secrets.json
export REDIRECT_URI=http://seu-servidor:8000/auth/callback
uvicorn main:app --host 0.0.0.0 --port 8000
```

### 3. Autenticar

Acesse `http://seu-servidor:8000/auth/url` (ou clique em "Entrar com o Google" no player).
Após autorizar, o token será salvo em `token.json`.

### 4. Player

Abra `http://seu-servidor:8000/web/index.html` (sirva o arquivo `web/` com qualquer servidor estático, ou acesse diretamente via navegador).

## Endpoints

| Método | Caminho | Descrição |
|--------|---------|-----------|
| GET | `/auth/url` | URL de autorização OAuth |
| GET | `/auth/callback?code=...` | Troca code por tokens |
| GET | `/files` | Lista vídeos do Drive |
| GET | `/stream/{fileId}` | Proxy de streaming com suporte a Range |

## Requisitos

- Python 3.10+
- Conta Google com acesso ao Drive
- Projeto no Google Cloud Console com Drive API ativada
