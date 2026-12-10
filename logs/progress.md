# Build progress

## 2026-12-09 — Frontend/backend integration

- [x] Reviewed existing screens and available API contracts.
- [x] Identified supported scope: registration, login, refresh, own profile, districts and hospitals.
- [x] Implement shared API client and authentication state: bearer tokens, one shared refresh for concurrent requests, readable validation/network errors, session restoration and logout.
- [x] Connect registration and login forms: phone/DOB contract, live district dropdown, prior counts, explicit opt-in and server validation.
- [x] Connect profile dashboard and hospital directory: GET/PATCH `/me`, verified hospitals and district filter, loading/error/empty states.
- [x] Protect routes and remove reachable mock workflows: donor pages require login; unfinished donation pages show pending status; admin routes link to password-protected Django admin.
- [x] Run automated checks and record results below.
- [x] Write application startup guide in `app_run.md`.

### Verification

- `npm test`: 7 API-client tests passed. Covers public request isolation, concurrent refresh, invalid refresh, network failure, logout during refresh, field errors and refresh throttling.
- `npm run build`: passed.
- `npm run lint`: zero errors; two existing useMemo dependency warnings in unused admin prototypes (`UserManagement.jsx`, `AdminDashboard.jsx`). Removed unused React imports exposed by the lint run.
- Django account suite: 10 tests passed with isolated SQLite settings.
- Browser check against a real local Django HTTP server: district dropdown loaded; registration succeeded; phone/DOB login succeeded; profile name/address saved; reload restored session and saved fields; hospital empty state rendered; logout returned to login.
- Browser test used an in-memory SQLite database and synthetic donor data. It did not use or modify a development/production database. PostgreSQL execution is still unverified locally because Docker/PostgreSQL is not available in this environment.

### Session behavior and scope

Tokens are held in sessionStorage for the current tab. Reload restores the session using `/me`; access-token expiry triggers one refresh and retry. Invalid refresh logs out; temporary network errors allow retry without discarding the refresh token. Logout clears the browser session but does not revoke an already issued token on the server. Cookie-based authentication/OTP and server revocation remain production-hardening work.

The frontend only exposes implemented account/reference-data features. Donation history, health charts, clinical eligibility, requirements, admin case workflows and notifications still need backend implementation. Prototype source files remain available but their mock pages are no longer routed.

### Next feature

Implement the donation model, own-donation list/create APIs and health-stat endpoints; then connect the donation screens and dashboard charts. Record each completed stage here.
