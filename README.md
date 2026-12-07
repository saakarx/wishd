# wishd. — Visual Wishlist Organizer

| Part | Stack | Folder |
|---|---|---|
| API | Python · FastAPI · MongoDB (Motor) | `backend/` |
| Mobile app | React Native · Expo SDK 58 · expo-router | `mobile/` |
| Website | React · Vite · TypeScript | `web/` |
| Photos | Cloudinary (signed direct uploads) | — |
| Login | Google + Apple only (no email/OTP) | — |

## 1. Accounts / keys you need
1. **MongoDB** — Atlas free cluster → `MONGODB_URI`.
2. **Cloudinary** — cloud name, API key, API secret.
3. **Google** — Google Cloud console → OAuth clients: *Web*, *iOS*, *Android*. Web client ID goes in the API (`GOOGLE_CLIENT_IDS`), the web app and the mobile app.
4. **Apple** — App ID with Sign in with Apple (mobile, bundle `com.wishd.app`) + a *Services ID* for the website (optional; the Apple button is hidden on web until you set it).
5. `JWT_SECRET` — long random string (the API refuses to start with the default).

## 2. Backend
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env      # fill it in
uvicorn app.main:app --reload
pytest                    # needs requirements-dev.txt
```
Docker: `docker build -t wishd-api backend`.

## 3. Website
```bash
cd web && cp .env.example .env && npm install
npm run dev      # or: npm run build
```
Host `dist/` anywhere static. Every path must fall back to `index.html` (`_redirects` for Netlify and `vercel.json` are included) — public lists live at `/b/:slug`. Set the API's `PUBLIC_WEB_URL` and `CORS_ORIGINS` to this site.

## 4. Mobile
```bash
cd mobile && cp .env.example .env && npm install
npx expo prebuild && npx expo run:ios   # or run:android
```
Google sign-in and Apple sign-in are native modules, so Expo Go won't work; use a dev build (`eas build --profile development`).

## Behaviour notes
- **Currency**: auto-picked from the phone's region (web: browser language/timezone). Change it in Profile → Currency. Supported: INR USD GBP EUR AUD CAD NZD SGD ZAR PHP AED CNY. Other-currency items show converted with "≈" using daily rates (open.er-api.com, cached 12 h, static fallback).
- **Link auto-fill** works for most stores (JSON-LD / Open Graph). **Amazon is intentionally disabled** for now; the app says so and lets users fill in by hand. Flipkart etc. work when the page exposes product data; some stores block bots, then the user fills in by hand.
- **Sharing**: board → Share → public link `/s/{slug}` (rich WhatsApp/Instagram preview, then opens `/b/{slug}`). Gift mode lets friends reserve anonymously; the owner never sees who.
- **Not built yet**: Amazon fetch, price alerts/history, push notifications, payments/Plus, translations (English only, as requested).
