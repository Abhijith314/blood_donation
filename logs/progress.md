# Build progress

## 2026-12-19 — Request workflow implementation

- [x] Stage 1: visible **Donor login** and **Admin sign in** on public navigation, coordinator entry page and cross-link from donor login. Uses existing Django staff password authentication; donor registration cannot provision staff. Production frontend build passed (existing chart bundle size warning).
- [x] Stage 2: persisted blood-request creation and My Requests. Mixed BLOOD/SDP/WBC needs, verified hospital selection, PENDING-only creation, own-request pagination/detail and validation. Donor dashboard links are connected; admin creation uses the same serializer. Request API/admin creation tests passed on isolated SQLite.
- [x] Stage 3: Django admin request queue with status/group/district/type filters, dedicated verification form, approve/reject services and immutable review records. Approval requires both verification checks; rejection requires a reason. Default admin fields cannot overwrite workflow state. Shared API review actions require staff model permissions; session actions enforce CSRF.

Final validation: all 33 backend tests passed (15 request workflow tests plus 18 existing tests), migration consistency passed, 11 frontend tests passed, build passed. Lint: no errors, two existing unused-admin-prototype warnings. The build reports the existing large chart/application bundle warning.

- Applied `requirements.0001_initial` on isolated Neon branch `dev-blood-requests-20261219` and ran `check_request_workflow`: creation, private history, donor denial, approval, rejection, audit and duplicate-review checks passed on PostgreSQL. All synthetic test rows were rolled back.
- Applied the same additive migration through a direct connection to the app's configured Neon branch (`production`). Verified the request table is queryable. Existing donor/donation tables were preserved; `.env` was not rewritten. The isolated development branch is retained.
- No browser automation run was performed for this stage. Django admin pages and form submissions were exercised by the server tests; frontend compilation and API-client tests passed.
- No staff account or hospital record was seeded. Existing staff can sign in; use `createsuperuser` and verified hospital setup in `app_run.md` when needed.
- Updated `project_status.md` after each stage and extended `app_run.md` with request submission/review instructions and the rollback-only workflow check command.

**Next feature:** configurable eligibility and matching, then Open Cases, donor acceptance/My Responses, and atomic mark-donated/fulfilment. Approval currently records a verified decision; it does not send WhatsApp alerts.


Current feature status and ordered acceptance checklists: [project_status.md](project_status.md). Startup instructions: [app_run.md](app_run.md).

## 2026-12-19 — Master-workflow review and gap tracking

Historical review immediately before the implementation above. Its missing-request/admin findings and next-step recommendation have now been addressed by stages 1–3.

- [x] Reviewed `docs/BDK_Project_Plan.md`, beginning at line 75 (roles/core workflow), alongside its schema, API, UI and notification sections.
- [x] Compared the plan against actual frontend routes, backend endpoints/models, Django admin registrations and existing test definitions.
- [x] Confirmed donor login exists at `/login`; frontend `/admin` only links to Django's password-protected `/admin/`. There is no prominent admin navigation entry and no working React coordinator dashboard.
- [x] Confirmed Raise Blood Request, Open Cases, My Requests, My Responses, approval/rejection, acceptance and mark-donated/fulfilment are missing. Existing admin prototype files are not connected features.
- [x] Recognized the December 12 donation implementation: create/list, prior-count transfers, totals and health charts are now connected. Eligibility is still missing; donation edit/delete is not implemented.
- [x] Created `project_status.md` with the nine-step source workflow mapped to code, implementation evidence, ordered completion checklists and acceptance criteria.
- [x] Recorded plan ambiguities: admin auto-approval versus PENDING-first review, manual group sharing versus automatic posting, and contact visibility before acceptance.
- [x] Clarified historical progress below so earlier missing-feature notes do not override newer work.

**Next implementation:** clarify visible donor/admin entry points, then deliver request schema + Raise Blood Request + My Requests, followed by Django admin review/approval. Complete matching, acceptance and atomic donation confirmation before notifications.

**Verification:** source/document review only; no runtime tests were rerun and no application/database changes were made. December 12's test and database results remain historical evidence. Admin-account availability and live deployment behavior were not checked in this review.

## 2026-12-12 — Indian phone entry and donation history

- Separate editable country code defaults to +91 on registration/login; API identities remain E.164.
- Replaced donation prototypes with authenticated create/list, persisted optional health measurements and paginated history.
- Dashboard shows lifetime counts, monthly recorded donations, and weight/BP/hemoglobin/pulse charts; missing readings stay blank.
- Historical donations already included in registration counts transfer one prior count atomically, avoiding double counting.
- Reviewed the master plan and updated relevant split guides in the Git-ignored `docs` folder.
- Tested the additive migration and API flow on Neon branch `dev-donation-history-20261212`; temporary test records were rolled back. The development branch is retained.
- Applied `donations.0001_initial` to the connected database via a direct connection; existing tables and records preserved.
- Validation: 18 backend tests, 10 frontend tests, migration consistency, PostgreSQL smoke checks and production build. Lint has no errors and two existing warnings in prototype admin screens.


## 2026-12-09 — Frontend/backend integration

Historical milestone: the donation/history/chart gaps and next-feature note below were superseded by the December 12 implementation. The current remaining-work tracker is `project_status.md`.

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

At this milestone, the frontend only exposed account/reference-data features. Donation history and health charts were added on December 12. Eligibility, requirements, admin case workflows and notifications remain incomplete as of the December 19 review. Admin prototype source files remain available but their mock pages are not routed.

### Next feature at this historical milestone (completed December 12)

The donation model, own-donation list/create APIs, health-stat endpoints and connected donation screens/charts were the next feature on December 9 and were delivered in the December 12 milestone above. Continue with the request/coordinator workflow in `project_status.md`.
