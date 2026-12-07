# Detecting Possible Domestic Violence from Audio

A prototype API that classifies audio clips associated with an existing alert. It stores users, alerts, and results for each audio window in PostgreSQL and can send Telegram notifications. The API does not record audio or detect keywords: the client creates the alert and uploads each clip.

The model's output is an estimate, not confirmation of an incident. The API does not implement authentication. Run it in a test environment and do not use personal data or sensitive recordings.

## Demo

[![Live demo of FastAPI classifying six audio windows from Amanu](doc/demo.gif)](doc/demo.mp4)

[Watch the MP4](doc/demo.mp4) to see a live FastAPI and PostgreSQL 16 session receive `POST /alerts` followed by six 4-second WAV windows via `POST /predict` from the Amanu Android app.

## Quick start

You'll need Git, Docker with Compose, and `curl` and `jq` for the examples:

```sh
git clone https://github.com/nukkua/violence-detection-ba.git
cd violence-detection-ba
cp .env.example .env
docker compose up -d --build
curl --fail-with-body http://localhost:8000/health
```

Wait for PostgreSQL and the API to start before calling `/health`. The API creates the database tables at startup. Interactive API documentation is available at [http://localhost:8000/docs](http://localhost:8000/docs). Check that `db_ok` is `true`. The `model_loaded` field always reports `false`; the endpoint does not check whether the model is loaded.

To run the API outside the container with [uv](https://docs.astral.sh/uv/), first stop the Compose `api` service if it's running. The project pins Python 3.13 in [.python-version](.python-version). Start only PostgreSQL and connect the local API to the published port:

```sh
docker compose up -d db
uv sync --locked
POSTGRES_HOST=127.0.0.1 uv run --no-sync uvicorn app.main:app --env-file .env
```

The [.env.example](.env.example) template lists the `POSTGRES_*` variables and `MODEL_VERSION`, which changes the version reported by the API but does not select a different weights file. To test Telegram delivery, set `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` in `.env` using a test bot and chat. Git does not ignore `.env`; do not commit it.

## Try a prediction

From the repository root, create a test alert and upload the sample WAV. If you've configured Telegram, use a test chat: an urgent window can trigger a notification even without `final=true`.

```sh
sh curls/predict
```

The [example](curls/predict) creates an alert with `POST /alerts`, then sends its `id` as `alert_id` alongside `audio` in a multipart request to `POST /predict`. Use the same ID to submit more windows. `window_ix`, `start_ms`, and `dur_ms` are optional metadata; `final=true` marks the last request. The response includes `label` (`violence` or `non_violence`), `confidence`, `urgent`, `sent`, and `server_agg`, a rolling summary with the window count, maximum and mean scores, and decision.

| Endpoint | Purpose |
| --- | --- |
| `GET /health` | Report basic API status and check PostgreSQL connectivity. |
| `POST /alerts`, `GET /alerts`, `GET /alerts/{alert_id}`, `DELETE /alerts/{alert_id}` | Create, list, retrieve, or request deletion of alerts. |
| `POST /predict` | Classify and store an audio window. Try to notify Telegram if the window is urgent, or when `final=true` arrives and no urgent notification has been sent. |
| `POST /alerts/{alert_id}/send` | Send an alert to Telegram manually. |
| `POST /notify` | Stub endpoint; does not send messages. |
| `/users`, `/users/{user_id}` | Create, list, retrieve, update (PATCH/PUT), and delete users. |

## Model and data

The service runs inference with a convolutional recurrent neural network (CRNN) with a bidirectional GRU and temporal attention. The model is built in [app/ml/arch.py](app/ml/arch.py), and its [trained weights](app/ml/crnn_att.weights.h5) are loaded on the first prediction.

The documented input format is **16 kHz** WAV. The service combines channels if needed, trims or pads the audio to four seconds, and computes a normalized 64-band log-mel spectrogram. Use [sample.wav](sample.wav) to test the API. The repository does not include the training dataset, a training pipeline, or evaluation results.

## Project structure and tech stack

| Path | Contents |
| --- | --- |
| [app/main.py](app/main.py), [app/routers/](app/routers/), [app/schemas/](app/schemas/) | FastAPI routes and Pydantic schemas, served by Uvicorn. |
| [app/db.py](app/db.py), [app/models/](app/models/) | Persistence with SQLAlchemy, psycopg, and PostgreSQL 16 in Compose. |
| [app/ml/](app/ml/) | Inference with TensorFlow, Keras, NumPy, and SoundFile. |
| [app/services/telegram.py](app/services/telegram.py) | Sends text and, when coordinates are available, a location through the Telegram API using HTTPX. |
| [curls/](curls/), [tests/](tests/) | curl examples and smoke tests written in Fish. |
| [docker-compose.yml](docker-compose.yml), [pyproject.toml](pyproject.toml), [uv.lock](uv.lock) | Local services and Python dependencies. |

See [commands.txt](commands.txt) for maintenance commands.
