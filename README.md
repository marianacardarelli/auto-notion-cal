# auto-notion-cal

Automatización para volcar eventos de **Google Calendar** a páginas de una base de datos de **Notion**. Pensada para uso interno del equipo de 6 grados.

Estado: v1 — sentido único (Calendar → Notion), ejecución manual.

## Requisitos

- Python 3.10 o superior.
- Una cuenta de Google con el calendario que quieras sincronizar.
- Un workspace de Notion con permiso para crear integraciones.

## Instalación

```bash
git clone https://github.com/marianacardarelli/auto-notion-cal.git
cd auto-notion-cal
python -m venv .venv
.venv\Scripts\activate          # Windows. En macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

## Configuración

Es la parte más larga: hay que obtener credenciales en dos sitios distintos.

### 1) Notion

1. Ve a https://www.notion.so/my-integrations y pulsa **+ New integration**.
2. Dale un nombre (p.ej. `auto-notion-cal`), elige el workspace y guarda.
3. En la pestaña **Capabilities**, asegúrate de tener marcado "Insert content".
4. Copia el **Internal Integration Secret** (empieza por `secret_...`) — esto es el `NOTION_TOKEN` del `.env`.
5. Crea la base de datos de Notion donde van a caer los eventos. Esquema mínimo de propiedades:
   - **Titulo** (tipo *Title*)
   - **Fecha** (tipo *Date*)
   - **Calendar ID** (tipo *Text*) — guarda el ID único del evento de Calendar, útil más adelante para evitar duplicados.
6. En la página de esa BBDD: arriba a la derecha, **·· · → Connections → Connect to** → busca tu integración y selecciónala. Sin esto, la API no puede escribir ahí.
7. Copia el ID de la BBDD: en la URL `https://www.notion.so/<workspace>/<DATABASE_ID>?v=...`, son los 32 caracteres antes del `?v=`.

### 2) Google Calendar

1. Ve a https://console.cloud.google.com/ y crea un proyecto nuevo (o usa uno existente).
2. Busca **APIs y servicios → Biblioteca**, activa **Google Calendar API**.
3. **APIs y servicios → Pantalla de consentimiento OAuth**: configúrala como "Externa", añade tu propio email como usuario de prueba.
4. **APIs y servicios → Credenciales → + Crear credenciales → ID de cliente OAuth**.
5. Tipo de aplicación: **Aplicación de escritorio**. Dale un nombre y guarda.
6. **Descarga el JSON** y guárdalo como `credentials.json` en la raíz del proyecto. No lo subas — ya está en `.gitignore`.

### 3) Variables de entorno

Copia la plantilla y rellénala:

```bash
copy .env.example .env       # Windows. En macOS/Linux: cp .env.example .env
```

Edita `.env` y rellena `NOTION_TOKEN`, `NOTION_DATABASE_ID`. Deja `GOOGLE_CALENDAR_ID=primary` si quieres tu calendario principal.

## Uso

```bash
python sync.py
```

La primera vez se abrirá una ventana del navegador para que autorices el acceso al calendario. A partir de ahí, `token.json` (gitignored) guarda el permiso y no vuelve a pedirlo.

## Estructura del proyecto

```
.
├── README.md
├── .gitignore
├── .env.example         # plantilla de variables de entorno
├── requirements.txt
└── sync.py              # script principal
```

Archivos que aparecen al usarlo (todos gitignored):

- `.env` — tus credenciales reales.
- `credentials.json` — el OAuth client descargado de Google Cloud.
- `token.json` — el token de acceso, generado tras la primera autorización.
- `.venv/` — el entorno virtual de Python.

## Limitaciones conocidas (v1)

- **Duplicados**: si ejecutas dos veces, crea las páginas dos veces. Pendiente para v2: usar la propiedad `Calendar ID` para detectar y saltar duplicados.
- **Borrados**: si un evento desaparece de Calendar, no se borra de Notion.
- **Updates**: si un evento cambia en Calendar, no se actualiza en Notion (se crearía una página nueva).
- **Asistentes, descripción, ubicación**: el v1 solo sincroniza título y fecha. Añadir más campos es trivial: editar `create_notion_page` en `sync.py`.

## Licencia

Por decidir.
