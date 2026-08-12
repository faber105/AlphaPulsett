# AlphaPulse production deployment

## Recommended layout

- **Vercel:** `mini_app` frontend (static Vite build).
- **Railway service 1:** API (`uvicorn api.main:app --host 0.0.0.0 --port $PORT`).
- **Railway service 2:** Telegram bot (`python -m bot.main`).
- **Railway service 3:** Celery worker (`celery -A signal_engine.scheduler.celery_app worker --loglevel=info --concurrency=2`).
- **Railway service 4:** Celery beat (`celery -A signal_engine.scheduler.celery_app beat --loglevel=info`).
- **Managed PostgreSQL + Redis:** Railway plugins or external managed services.

Do not deploy the Celery worker/beat as Vercel Functions. Vercel Functions are request/scheduled workloads with bounded execution; the persistent market-data worker belongs on a long-running service. Vercel also now offers longer-running Functions and WebSockets, but this project is deliberately kept on a dedicated worker so the 15-second scheduler and Pocket Option connection are not tied to HTTP invocations.

## Pocket Option

The signal engine now prefers Pocket Option data whenever `PO_ENABLED=true` and the asset is mapped in `signal_engine/pocket_option_fetcher.py`. It uses the unofficial `pocket-option` 0.4.0 async SDK and only reads market data; it does not place trades.

Required variables:

- `PO_SESSION`
- `PO_UID`
- `PO_DEMO=true` for initial testing
- `PO_REGION=DEMO`
- `PO_PLATFORM=2`
- `PO_OTC=false` (turn on only when you intentionally want OTC symbols)

The SDK documentation says the session/UID are taken from the browser WebSocket auth payload and supports real-time streams and historical market data. Validate the connection with a demo account first.

## Vercel frontend

Set `VITE_API_BASE_URL` in the Vercel project to the public URL of the Railway API, ending in `/api`.

## Railway commands

Use the same repository for each service and change only the start command. All services must share the same environment variables and database/Redis URLs.

### API
`uvicorn api.main:app --host 0.0.0.0 --port $PORT`

### Bot
`python -m bot.main`

### Worker
`celery -A signal_engine.scheduler.celery_app worker --loglevel=info --concurrency=2`

### Beat
`celery -A signal_engine.scheduler.celery_app beat --loglevel=info`

The restart policy is configured to restart failed containers.
