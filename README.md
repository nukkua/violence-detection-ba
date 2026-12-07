# Detección de posible violencia intrafamiliar a partir de audio

Prototipo de API que clasifica fragmentos de audio asociados a una alerta existente. Guarda usuarios, alertas y resultados por ventana en PostgreSQL y puede enviar notificaciones por Telegram. La API no captura audio ni detecta palabras clave: el cliente crea la alerta y sube cada fragmento.

El resultado es una estimación del modelo, no una confirmación de un incidente. La API no implementa autenticación: ejecútala en un entorno de pruebas y no uses datos personales ni grabaciones sensibles.

## Inicio rápido

Necesitas Git, Docker con Compose, `curl` y `jq` (para los ejemplos):

```sh
git clone https://github.com/nukkua/violence-detection-ba.git
cd violence-detection-ba
cp .env.example .env
docker compose up -d --build
curl --fail-with-body http://localhost:8000/health
```

Espera a que PostgreSQL y la API arranquen antes de consultar `/health`. La API crea las tablas al iniciar. La documentación interactiva está en [http://localhost:8000/docs](http://localhost:8000/docs). Comprueba que `db_ok` sea `true`; el campo `model_loaded` de este endpoint siempre devuelve `false` y no comprueba la carga del modelo.

Para ejecutar la API fuera del contenedor con [uv](https://docs.astral.sh/uv/), detén primero el servicio `api` de Compose si está activo. El proyecto fija Python 3.13 en [.python-version](.python-version). Arranca solo PostgreSQL y conecta la API local al puerto publicado:

```sh
docker compose up -d db
uv sync --locked
POSTGRES_HOST=127.0.0.1 uv run --no-sync uvicorn app.main:app --env-file .env
```

La plantilla [.env.example](.env.example) define las variables `POSTGRES_*` y la versión del modelo reportada por la API (`MODEL_VERSION`, que no cambia el archivo de pesos). Si quieres probar envíos reales, configura `TELEGRAM_BOT_TOKEN` y `TELEGRAM_CHAT_ID` en `.env` con un bot y un chat de prueba. Git no ignora `.env`: no lo incluyas en commits.

## Probar una predicción

Desde la raíz del repositorio, crea una alerta de prueba y envía el WAV de ejemplo. Si configuraste Telegram, usa un chat de pruebas: una ventana urgente puede disparar un envío incluso sin `final=true`.

```sh
sh curls/predict
```

El [ejemplo](curls/predict) crea una alerta con `POST /alerts` y usa su `id` como `alert_id` en la petición multipart a `POST /predict`, junto con `audio`. Puedes enviar más ventanas con el mismo identificador. `window_ix`, `start_ms` y `dur_ms` son metadatos opcionales; `final=true` marca la última petición. La respuesta incluye `label` (`violence` o `non_violence`), `confidence`, `urgent`, `sent` y el resumen acumulado `server_agg` (número de ventanas, máximo, media y decisión).

| Ruta | Función |
| --- | --- |
| `GET /health` | Estado básico de la API y comprobación de PostgreSQL. |
| `POST /alerts`, `GET /alerts`, `GET /alerts/{alert_id}`, `DELETE /alerts/{alert_id}` | Crear, listar, consultar y solicitar el borrado de alertas. |
| `POST /predict` | Clasificar y guardar una ventana. Intenta notificar a Telegram si es urgente o, si no se envió un aviso urgente, al recibir `final=true`. |
| `POST /alerts/{alert_id}/send` | Enviar manualmente una alerta por Telegram. |
| `POST /notify` | Endpoint simulado: no envía mensajes. |
| `/users`, `/users/{user_id}` | Crear, listar, consultar, actualizar (PATCH/PUT) y eliminar usuarios. |

## Modelo y datos

El servicio ejecuta inferencia con una red convolucional recurrente (CRNN) con GRU bidireccional y atención temporal. El modelo se construye en [app/ml/arch.py](app/ml/arch.py) y sus [pesos entrenados](app/ml/crnn_att.weights.h5) se cargan en la primera predicción.

La entrada documentada es WAV a **16 kHz**: el servicio combina los canales si es necesario, recorta o rellena el audio hasta 4 segundos y calcula un espectrograma log-mel normalizado de 64 bandas. [sample.wav](sample.wav) sirve para probar la API. El repositorio no incluye el conjunto de entrenamiento, un pipeline de entrenamiento ni resultados de evaluación.

## Estructura y tecnologías

| Ruta | Contenido |
| --- | --- |
| [app/main.py](app/main.py), [app/routers/](app/routers/), [app/schemas/](app/schemas/) | API en FastAPI y esquemas Pydantic, servidos con Uvicorn. |
| [app/db.py](app/db.py), [app/models/](app/models/) | Persistencia con SQLAlchemy, psycopg y PostgreSQL 16 en Compose. |
| [app/ml/](app/ml/) | Inferencia con TensorFlow, Keras, NumPy y SoundFile. |
| [app/services/telegram.py](app/services/telegram.py) | Envío de texto y, si hay coordenadas, ubicación por la API de Telegram mediante HTTPX. |
| [curls/](curls/), [tests/](tests/) | Ejemplos con curl y pruebas de humo escritas en Fish. |
| [docker-compose.yml](docker-compose.yml), [pyproject.toml](pyproject.toml), [uv.lock](uv.lock) | Servicios locales y dependencias de Python. |

Consulta [commands.txt](commands.txt) para ver los comandos de mantenimiento.
