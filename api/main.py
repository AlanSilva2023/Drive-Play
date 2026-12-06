import os
import io
from fastapi import FastAPI, Request, HTTPException, Query
from fastapi.responses import StreamingResponse
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

app = FastAPI(title="Drive Play API")

CLIENT_SECRETS_FILE = os.getenv("GOOGLE_CLIENT_SECRETS", "client_secrets.json")
TOKEN_FILE = os.getenv("GOOGLE_TOKEN_FILE", "token.json")
REDIRECT_URI = os.getenv("REDIRECT_URI", "http://localhost:8000/auth/callback")
SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]


@app.get("/")
def root():
    return {"service": "drive-play-api", "status": "ok"}


@app.get("/auth/url")
def auth_url():
    """Retorna a URL de autorização OAuth2 do Google."""
    if not os.path.exists(CLIENT_SECRETS_FILE):
        raise HTTPException(
            500,
            "client_secrets.json nao encontrado. Crie as credenciais OAuth no Google Cloud Console.",
        )
    flow = Flow.from_client_secrets_file(
        CLIENT_SECRETS_FILE, scopes=SCOPES, redirect_uri=REDIRECT_URI
    )
    authorization_url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
    )
    return {"url": authorization_url}


@app.get("/auth/callback")
def auth_callback(code: str = Query(...)):
    """Troca o código de autorizacao por tokens e salva em token.json."""
    flow = Flow.from_client_secrets_file(
        CLIENT_SECRETS_FILE, scopes=SCOPES, redirect_uri=REDIRECT_URI
    )
    flow.fetch_token(code=code)
    with open(TOKEN_FILE, "w") as f:
        f.write(flow.credentials.to_json())
    return {"status": "authenticated", "token_file": TOKEN_FILE}


def _get_creds() -> Credentials:
    if not os.path.exists(TOKEN_FILE):
        raise HTTPException(401, "Nao autenticado. Acesse /auth/url primeiro.")
    return Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)


@app.get("/files")
def list_files():
    """Lista videos do Google Drive."""
    creds = _get_creds()
    service = build("drive", "v3", credentials=creds)
    response = (
        service.files()
        .list(
            q="mimeType contains 'video/' and trashed = false",
            fields="files(id, name, mimeType, size, webContentLink, thumbnailLink)",
            pageSize=100,
            orderBy="modifiedTime desc",
        )
        .execute()
    )
    return {"files": response.get("files", [])}


@app.get("/stream/{file_id}")
def stream(file_id: str, request: Request):
    """Proxy de streaming de um video do Drive com suporte a Range (HTML5 video)."""
    creds = _get_creds()
    service = build("drive", "v3", credentials=creds)

    meta = service.files().get(fileId=file_id, fields="name, mimeType, size").execute()
    mime_type = meta.get("mimeType", "video/mp4")
    total_size = int(meta.get("size") or 0)

    request_media = service.files().get_media(fileId=file_id)
    buffer = io.BytesIO()
    downloader = MediaIoBaseDownload(buffer, request_media)
    done = False
    while not done:
        _, done = downloader.next_chunk()
    data = buffer.getvalue()

    # Suporte a Range para permitir seek no player
    range_header = request.headers.get("range")
    start = 0
    end = len(data) - 1
    status = 200

    if range_header and len(data) > 0:
        try:
            _, spec = range_header.split("=")
            parts = spec.split("-")
            start = int(parts[0]) if parts[0] else 0
            end = int(parts[1]) if parts[1] else len(data) - 1
            start = max(0, min(start, len(data) - 1))
            end = max(start, min(end, len(data) - 1))
            status = 206
        except (ValueError, IndexError):
            start = 0
            end = len(data) - 1
            status = 200

    data = data[start : end + 1]

    headers = {
        "Content-Type": mime_type,
        "Accept-Ranges": "bytes",
        "Content-Length": str(len(data)),
        "Content-Range": f"bytes {start}-{end}/{len(data)}",
    }
    return StreamingResponse(iter([data]), status_code=status, headers=headers, media_type=mime_type)