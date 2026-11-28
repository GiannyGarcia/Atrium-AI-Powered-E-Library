# Atrium

Phase 1 foundation for the IPT102 final practical examination: one public-domain library, an Android app, and a website on a shared API.

## Run the prototype

API, from `atrium/api`:

```powershell
python -m pip install -r requirements.txt
python -m uvicorn app:app --reload --port 8000
```

If `python` opens the Microsoft Store, call the installed interpreter instead:

```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" -m uvicorn app:app --reload --port 8000
```

Website, from `atrium/web`:

```powershell
npm install
npm run dev
```

Open http://127.0.0.1:5173

Android: open `atrium/android` in Android Studio, or run `gradlew assembleDebug`. The debug APK is `android/app/build/outputs/apk/debug/app-debug.apk`. It talks to `http://10.0.2.2:8000` (the emulator's address for this computer). Change **API server** on the sign-in screen if the phone is on the same network.

## Demo accounts

| Person | Email | Password |
|---|---|---|
| Member | reader@atrium.library | Atrium2026 |
| Librarian | librarian@atrium.library | Atrium2026 |

Guests do not need an account. A guest session allows 5 downloads. A member account allows 10. Both limits are returned by the API. Counting a real file download is Phase 3.

## Phase 1 includes

- Register, sign in, log out, and guest access
- Dashboard navigation on the website and in the Android app
- Shared schema for users, sessions, books, favorites, library items, and downloads
- The embedded agent plan, served by the API and shown inside both apps

The agent does not call a model yet. Book files are not loaded yet. Wasmer deployment is Phase 3.

## Tests

From `atrium/api`:

```powershell
python -m pytest -q
```

Initial technical notes: `docs/PHASE1-TECHNICAL.md`.

Presentation: `Atrium-Phase1-Presentation.pptx` in the folder above this project.
