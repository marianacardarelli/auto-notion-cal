"""
auto-notion-cal — Calendar -> Notion (una direccion, manual)

Lee los eventos proximos del Google Calendar configurado y crea una pagina
por cada uno en una base de datos de Notion.

Uso:
    python sync.py

Configuracion previa: ver README.md.
"""

import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dotenv import load_dotenv
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from notion_client import Client as NotionClient

load_dotenv()

NOTION_TOKEN = os.environ["NOTION_TOKEN"]
NOTION_DATABASE_ID = os.environ["NOTION_DATABASE_ID"]
GOOGLE_CALENDAR_ID = os.environ.get("GOOGLE_CALENDAR_ID", "primary")
DAYS_AHEAD = int(os.environ.get("DAYS_AHEAD", "30"))

SCOPES = ["https://www.googleapis.com/auth/calendar.readonly"]
TOKEN_PATH = Path("token.json")
CREDENTIALS_PATH = Path("credentials.json")


def get_calendar_service():
    """Autentica con Google Calendar y devuelve el cliente.

    Primera ejecucion: abre el navegador para que el usuario consienta el acceso.
    Guarda el token en token.json (gitignored) para futuras ejecuciones.
    """
    creds = None
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not CREDENTIALS_PATH.exists():
                raise FileNotFoundError(
                    "Falta credentials.json. Descargalo desde Google Cloud Console "
                    "(OAuth 2.0 Client ID tipo Desktop) y ponlo en la raiz del proyecto."
                )
            flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_PATH), SCOPES)
            creds = flow.run_local_server(port=0)
        TOKEN_PATH.write_text(creds.to_json())
    return build("calendar", "v3", credentials=creds)


def get_upcoming_events(service, days_ahead):
    """Devuelve los eventos desde ahora hasta `days_ahead` dias adelante."""
    now = datetime.now(timezone.utc)
    time_max = now + timedelta(days=days_ahead)
    events_result = service.events().list(
        calendarId=GOOGLE_CALENDAR_ID,
        timeMin=now.isoformat(),
        timeMax=time_max.isoformat(),
        singleEvents=True,
        orderBy="startTime",
        maxResults=250,
    ).execute()
    return events_result.get("items", [])


def event_start(event):
    """Devuelve la fecha/hora de inicio del evento como ISO string."""
    start = event["start"]
    return start.get("dateTime", start.get("date"))


def event_end(event):
    """Devuelve la fecha/hora de fin del evento como ISO string."""
    end = event["end"]
    return end.get("dateTime", end.get("date"))


def get_data_source_id(notion, database_id):
    """Resuelve el data_source_id a partir del database_id.

    Desde 2025 Notion usa el modelo de data sources: una database puede contener
    una o varias data sources, y las paginas se crean sobre la data source, no
    sobre la database directamente. Para BBDD simples siempre hay una sola.
    """
    db = notion.databases.retrieve(database_id=database_id)
    data_sources = db.get("data_sources", [])
    if not data_sources:
        raise RuntimeError(
            f"La BBDD {database_id} no tiene data sources. "
            f"Comprueba que la integracion tiene acceso a ella."
        )
    return data_sources[0]["id"]


def create_notion_page(notion, data_source_id, event):
    """Crea una pagina en la data source de Notion para el evento.

    NOTA: el esquema de la BBDD que esperamos es:
        - Titulo (title)         -> nombre del evento
        - Fecha (date)           -> inicio/fin del evento
        - Calendar ID (rich_text)-> id unico del evento en Calendar (para evitar duplicados luego)
    Si tu BBDD tiene otros nombres de propiedades, ajusta este diccionario.
    """
    properties = {
        "Titulo": {
            "title": [{"text": {"content": event.get("summary", "(sin titulo)")}}],
        },
        "Fecha": {
            "date": {
                "start": event_start(event),
                "end": event_end(event),
            }
        },
        "Calendar ID": {
            "rich_text": [{"text": {"content": event["id"]}}],
        },
    }
    notion.pages.create(parent={"data_source_id": data_source_id}, properties=properties)


def main():
    print("Autenticando con Google Calendar...")
    service = get_calendar_service()

    print(f"Buscando eventos en los proximos {DAYS_AHEAD} dias...")
    events = get_upcoming_events(service, DAYS_AHEAD)
    print(f"Encontrados {len(events)} eventos.")

    if not events:
        return

    notion = NotionClient(auth=NOTION_TOKEN)
    data_source_id = get_data_source_id(notion, NOTION_DATABASE_ID)
    for event in events:
        title = event.get("summary", "(sin titulo)")
        print(f"  -> Notion: {title}")
        create_notion_page(notion, data_source_id, event)

    print("Listo.")


if __name__ == "__main__":
    main()
