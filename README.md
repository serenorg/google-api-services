# Google API Services for SerenAI Publishers

REST API wrappers for Google services, designed for Seren Publisher integration.

## Services

| Service | Port | Google API | Publisher Slug |
|---------|------|------------|----------------|
| **Gmail** | 8001 | `https://gmail.googleapis.com/gmail/v1` | `gmail` |
| **Calendar** | 8002 | `https://www.googleapis.com/calendar/v3` | `google-calendar` |
| **Auth** (OAuth + token exchange) | 8003 | `https://oauth2.googleapis.com` | — |
| **Docs** | 8004 | `https://docs.googleapis.com/v1` | `google-docs` |
| **Sheets** | 8005 | `https://sheets.googleapis.com/v4` | `google-sheets` |
| **Contacts** | 8006 | `https://people.googleapis.com/v1` | `google-contacts` |
| **web-contacts** | 8008 | Public business websites | `web-contacts` |
| **tech-stack** | 8009 | Public website technologies | `tech-stack` |
| **tiktok** | 8010 | Public TikTok profiles and videos | `tiktok` |
| **instagram** | 8011 | Public Instagram profiles, posts and reels | `instagram` |
| **nano-banana** | 8012 | `https://generativelanguage.googleapis.com/v1beta` | `nano-banana` |

Each service lives in the directory of the same name (`gmail/`, `calendar/`,
`auth/`, `docs/`, `sheets/`, `contacts/`, `web_contacts/`, `nano-banana/`) and deploys through its
`cloudbuild-<service>.yaml`.

Nano-banana uses Seren's Gemini key and requires `X-Seren-Gateway-Secret` on
`/generate`, `/generate/4k`, `/edit` and `/blend`; `/health` remains public.
Set `GATEWAY_SECRET` and `GOOGLE_AI_STUDIO_API_KEY` for local use. Its Compose
host port is 8012 and container port is 8003. Deployment binds both from Secret
Manager (`nano-banana-gateway-secret` and `nano-banana-gemini-api-key`). It draws
with `gemini-nano-banana-3`; set `GEMINI_IMAGE_MODEL` to use another Gemini image
model.

## Architecture

```
User/Agent → Seren Gateway → Publisher → This Service → Google API
                  │                           │
                  └── Token Exchange ─────────┘
                      (Seren API key → Google access token)
```

### Authentication Flow

1. **First-time authorization**: User visits `/auth/google` to authorize Google access
2. **Token storage**: Refresh token stored (keyed by Seren user)
3. **API calls**: Seren Gateway exchanges API key for Google access token via `/token/exchange`
4. **Token refresh**: Access tokens refreshed automatically when expired

## Endpoints

### OAuth Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/auth/google` | Initiate Google OAuth flow |
| GET | `/auth/google/callback` | OAuth callback, stores refresh token |
| POST | `/token/exchange` | Exchange Seren API key for Google access token |

### Gmail API (`/gmail`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET | `/messages` | List messages (query params: `q`, `maxResults`, `pageToken`) |
| GET | `/messages/{id}` | Get message by ID |
| POST | `/messages/send` | Send email |
| DELETE | `/messages/{id}` | Delete message |
| POST | `/messages/{id}/trash` | Move to trash |
| POST | `/messages/{id}/modify` | Add/remove labels |
| GET | `/labels` | List labels |
| GET | `/threads` | List threads |
| GET | `/threads/{id}` | Get thread with messages |
| GET | `/drafts` | List drafts |
| POST | `/drafts` | Create draft |

### Calendar API (`/calendar`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET | `/calendars` | List calendars |
| GET | `/calendars/{id}` | Get calendar |
| GET | `/events` | List events (query params: `timeMin`, `timeMax`, `q`) |
| GET | `/events/{id}` | Get event |
| POST | `/events` | Create event |
| PUT | `/events/{id}` | Update event |
| PATCH | `/events/{id}` | Partial update event |
| DELETE | `/events/{id}` | Delete event |
| POST | `/quickAdd` | Create event from natural language |
| POST | `/freebusy` | Query free/busy times |
| GET | `/colors` | Get calendar colors |

## Local Development

```bash
# Install dependencies and run one service (repeat per service)
cd gmail && pip install -r requirements.txt && uvicorn main:app --port 8001 --reload
cd calendar && pip install -r requirements.txt && uvicorn main:app --port 8002 --reload
cd auth && pip install -r requirements.txt && uvicorn main:app --port 8003 --reload
cd docs && pip install -r requirements.txt && uvicorn main:app --port 8004 --reload
cd sheets && pip install -r requirements.txt && uvicorn main:app --port 8005 --reload
cd contacts && pip install -r requirements.txt && uvicorn main:app --port 8006 --reload

# Tests
python -m pytest tests
```

## Docker

```bash
# Build and run every service (plus a local Postgres for auth)
docker-compose up --build

# Or individually (build context is the repo root)
docker build -t seren-gmail -f gmail/Dockerfile .
docker build -t seren-calendar -f calendar/Dockerfile .
docker build -t seren-google-auth -f auth/Dockerfile .
docker build -t seren-docs -f docs/Dockerfile .
docker build -t seren-sheets -f sheets/Dockerfile .
docker build -t seren-contacts -f contacts/Dockerfile .
```

## Environment Variables

```bash
# Required for OAuth flow
GOOGLE_CLIENT_ID=your-client-id
GOOGLE_CLIENT_SECRET=your-client-secret
GOOGLE_REDIRECT_URI=https://google-api.serendb.com/auth/google/callback

# Database for token storage
DATABASE_URL=postgresql://user:pass@host:5432/db

# Encryption key for refresh tokens
TOKEN_ENCRYPTION_KEY=your-32-byte-key

# Optional - for local testing
GOOGLE_APPLICATION_CREDENTIALS=/path/to/credentials.json
```

## Deployment

Each service deploys to Google Cloud Run through Cloud Build, which builds
the image, pushes it and deploys it:

| Service | Cloud Build config | Cloud Run service |
|---------|--------------------|-------------------|
| Gmail | `cloudbuild-gmail.yaml` | `seren-gmail` |
| Calendar | `cloudbuild-calendar.yaml` | `seren-calendar` |
| Auth | `cloudbuild-auth.yaml` | `seren-google-auth` |
| Docs | `cloudbuild-docs.yaml` | `seren-docs` |
| Sheets | `cloudbuild-sheets.yaml` | `seren-sheets` |
| Contacts | `cloudbuild-contacts.yaml` | `seren-contacts` |

```bash
# Manual run; Cloud Build triggers set COMMIT_SHA themselves
gcloud builds submit --config cloudbuild-gmail.yaml \
  --substitutions=COMMIT_SHA=$(git rev-parse HEAD) .
```

## Testing with Seren MCP

```bash
# Check publisher health
seren mcp call execute_paid_api --publisher gmail --method GET --path /health

# List messages (requires OAuth authorization first)
seren mcp call execute_paid_api --publisher gmail --method GET --path /messages
```

## OAuth Scopes

`auth/config.py` (`Settings.google_scopes`) is the single source of truth for
the scopes Seren requests from Google, alongside the identity scopes `openid`,
`email` and `profile`. The `/auth/google` flow requests exactly that string and
stores it with the user's token. The Seren Gateway's Google OAuth provider
record must hold the same set plus the scopes listed under
[Gateway-only Scopes](#gateway-only-scopes), and nothing else: change scopes
with a pull request against `auth/config.py`, then update the Gateway record to
match. `tests/` checks that this list matches `auth/config.py`.

**Gmail:**

- `https://www.googleapis.com/auth/gmail.readonly`
- `https://www.googleapis.com/auth/gmail.send`
- `https://www.googleapis.com/auth/gmail.modify`

**Calendar:**

- `https://www.googleapis.com/auth/calendar`
- `https://www.googleapis.com/auth/calendar.events`

**Contacts:**

- `https://www.googleapis.com/auth/contacts.readonly`

**Sheets:**

- `https://www.googleapis.com/auth/spreadsheets` — full read/write for the Sheets publisher

**Docs:**

- `https://www.googleapis.com/auth/documents` — full read/write (Docs publisher does `documents.create` + `documents.batchUpdate`)

**Drive:**

- `https://www.googleapis.com/auth/drive.file` — per-file access for files the user explicitly authorizes through the Drive Picker UI (or that the app creates/shares)

> **Consent-screen alignment.** Every scope above is declared on the production
> OAuth consent screen. Requesting an undeclared scope causes Google to silently
> substitute a different (declared) scope at consent time — re-introducing
> issue #25. Broader Drive scopes (`drive.readonly`, `drive.metadata.readonly`)
> require Google product review and a CASA attestation.

> **Re-consent required after scope changes.** Existing refresh tokens do not
> automatically gain newly added scopes — affected users must run the OAuth
> flow again so a refresh token with the expanded scope set is stored.

## Gateway-only Scopes

The Seren Gateway's Google OAuth provider record
(`c95d05fb-3a93-4499-aa12-d108cde0424b`) also requests the scopes below, which
`/auth/google` does not. This difference is intended and permanent: the two
sign-in paths are not expected to match. The Gateway keeps these scopes because
live consumers need them. They are listed in `GATEWAY_ONLY_SCOPES` in
`auth/config.py`.

Any scope added to `Settings.google_scopes` must be declared on the consent
screen first, because Google silently substitutes another scope for an
undeclared one.

| Scope | Why the Gateway needs it |
|-------|--------------------------|
| `https://www.googleapis.com/auth/drive.readonly` | seren-core Employee hires require it |
| `https://www.googleapis.com/auth/contacts.other.readonly` | `google-contacts` `GET /otherContacts` |
| `https://www.googleapis.com/auth/presentations` | `google-slides` publisher |

Check the live Gateway record against `auth/config.py` (exit code 0 in sync,
1 drift, 2 the record could not be read; needs `pydantic-settings`):

```bash
SEREN_API_KEY=<key> python3 auth/scope_check.py
```

Exit code 0 means the record holds exactly `Settings.google_scopes` plus
`GATEWAY_ONLY_SCOPES`, and the output names the Gateway-only scopes. The check
is run by hand.

## Related

- Seren Publishers: `gmail`, `google-calendar`, `google-contacts`, `google-sheets`, `google-docs`
- Backend API: [https://docs.serendb.com](https://docs.serendb.com)

## License

MIT License - see [LICENSE](LICENSE) for details.
