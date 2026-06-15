# Implementation Plan: User Auth Pages

## Overview

This plan implements user authentication pages (Login, Landing, Profile) for the Second Life Commerce application. The implementation covers backend auth endpoints (FastAPI/Python), frontend pages and components (Next.js/TypeScript), session management via JWT, and route protection middleware. Tasks are ordered to build foundational pieces first (backend auth, data models), then frontend infrastructure (AuthContext, middleware), then individual pages.

## Tasks

- [ ] 1. Backend authentication infrastructure
  - [ ] 1.1 Add password_hash column to User model and create Alembic migration
    - Add `password_hash = Column(String(255), nullable=True)` to the User model in `backend/app/models/models.py`
    - Create a new Alembic migration file to add the `password_hash` column to the `users` table
    - Update `backend/requirements.txt` to include `python-jose[cryptography]` and `passlib[bcrypt]`
    - _Requirements: 7.1_

  - [ ] 1.2 Implement auth service with JWT token creation and password verification
    - Create `backend/app/services/auth_service.py`
    - Implement `hash_password(password: str) -> str` using bcrypt with cost factor 12
    - Implement `verify_password(plain: str, hashed: str) -> bool` using constant-time comparison
    - Implement `create_access_token(user) -> str` that creates a JWT with `sub` (user ID), `email`, `name`, `iat`, `exp` (24h), signed with secret from env
    - Implement `decode_token(token: str) -> dict` that verifies signature and expiration
    - Enforce password length constraints (min 8, max 72 characters)
    - _Requirements: 1.1, 3.1, 3.2, 3.4, 7.1, 7.2, 7.3, 7.4_

  - [ ] 1.3 Implement auth router with login and session endpoints
    - Create `backend/app/routers/auth.py`
    - Implement `POST /api/auth/login` that accepts `{email, password}`, validates credentials, returns `{token, user: {id, name, email}}`
    - Return 401 with `{"detail": "Invalid email or password"}` for invalid credentials
    - Implement `GET /api/auth/me` that decodes the Bearer token from Authorization header, returns `{id, name, email}` if valid
    - Return 401 for expired or invalid tokens
    - Register the auth router in `backend/main.py`
    - _Requirements: 1.1, 1.2, 2.1, 2.2, 2.3, 3.3, 3.5, 7.5_

  - [ ] 1.4 Implement profile endpoints on users router
    - Add `GET /api/users/me` to `backend/app/routers/` (new file or extend existing) that returns full user profile (id, name, email, budget_min, budget_max, purchase_history, wishlist, brand_preferences, created_at)
    - Add `PUT /api/users/me` that accepts `{name?, email?}`, validates inputs, checks for duplicate email (409 if conflict), updates and returns updated user
    - Require valid auth token for both endpoints
    - _Requirements: 6.1, 6.3, 6.5, 6.6, 8.4_

  - [ ] 1.5 Add seed data with hashed passwords for development
    - Update `backend/seed_personas.py` to hash passwords for existing seed users using bcrypt cost factor 12
    - Set a default development password (e.g., "password123") for all seed users
    - _Requirements: 7.1_

  - [ ]* 1.6 Write property tests for backend auth (Properties 1, 2, 5, 6, 8)
    - **Property 1: Valid credentials always produce a well-formed token** — For any valid user, login returns a JWT containing sub, email, name, iat, exp, verifiable with server secret
    - **Property 2: Invalid credentials always produce 401** — For any non-matching email/password combination, login returns 401
    - **Property 5: Expired token enforcement** — For any token with exp in the past, /api/auth/me returns 401
    - **Property 6: Password never leaks** — For any user, password hash and plaintext never appear in any API response or token payload
    - **Property 8: Duplicate email rejection** — For any profile update with an email belonging to another user, returns 409
    - **Validates: Requirements 1.1, 1.2, 3.3, 3.4, 6.6, 7.1, 7.2, 8.2**

- [ ] 2. Checkpoint - Backend auth complete
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 3. Frontend authentication infrastructure
  - [ ] 3.1 Create AuthContext provider with login, logout, and session validation
    - Create `frontend/src/lib/auth-context.tsx`
    - Implement `AuthContext` with `user`, `isAuthenticated`, `isLoading`, `login`, `logout`
    - On mount: check localStorage for token, if exists call `GET /api/auth/me` to validate
    - On valid response: set user state; on 401 or network error: clear token, set unauthenticated
    - `login(email, password)`: call `POST /api/auth/login`, store token in localStorage, set user state
    - `logout()`: clear localStorage token, reset state, redirect to `/login`
    - Expose `isLoading = true` while validating session on load
    - Wrap the app with `AuthProvider` in `frontend/src/app/layout.tsx`
    - _Requirements: 1.6, 1.7, 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7, 8.2_

  - [ ] 3.2 Implement Next.js middleware for route protection
    - Create `frontend/src/middleware.ts`
    - Define protected routes: `/dashboard`, `/profile`, `/returns/*`
    - Define public routes: `/`, `/login`
    - Check for auth token in cookies/localStorage (via request headers)
    - Redirect unauthenticated requests to protected routes to `/login`
    - Preserve the originally requested URL for post-login redirect
    - Redirect authenticated users from `/login` to `/dashboard`
    - Treat unlisted routes as public by default
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.7_

  - [ ]* 3.3 Write property tests for route protection logic (Property 3)
    - **Property 3: Route protection denies unauthenticated and allows authenticated** — For any protected route without a valid token, redirect to /login; with a valid token, allow access
    - **Validates: Requirements 4.1, 4.2**

- [ ] 4. Login page implementation
  - [ ] 4.1 Create Login page with form, validation, and error handling
    - Create `frontend/src/app/login/page.tsx`
    - Render form with email input, masked password input, and submit button
    - Use `react-hook-form` + `zod` for validation: email must be valid format, password must not be empty
    - Display inline validation errors adjacent to fields without making API calls
    - On submit: call `AuthContext.login()`, redirect to `/dashboard` on success
    - Display API error messages (401: "Invalid email or password", network error: connection error message)
    - Disable submit button and show loading indicator while request is in progress
    - Keep email value in field on connection error for retry
    - If already authenticated, redirect to `/dashboard`
    - Implement 10-second timeout with connection error display
    - _Requirements: 1.3, 1.4, 1.5, 1.7, 1.8, 1.9, 1.10, 8.1, 8.5_

  - [ ]* 4.2 Write unit tests for Login page validation (Property 9)
    - **Property 9: Login form rejects invalid email formats** — For any string that is not a valid email, validation rejects without API call
    - Test empty email, missing @, missing domain, empty password scenarios
    - **Validates: Requirements 1.4, 1.5**

- [ ] 5. Landing page implementation
  - [ ] 5.1 Create Landing page with hero, features, how-it-works, and stats sections
    - Create `frontend/src/app/(public)/page.tsx` or update existing `frontend/src/app/page.tsx`
    - Implement hero section with headline, subheadline, and CTA link to `/login`
    - Implement features section with at least 3 cards (AI grading, circular economy, sustainability) each with icon, title, and description
    - Implement "how it works" section with at least 3 ordered steps describing the return pipeline
    - Implement platform statistics section showing returns processed, products recovered, CO2 saved
    - Show loading indicator while fetching statistics
    - Show fallback message if statistics cannot be retrieved
    - Use `lucide-react` icons and shadcn/ui components
    - _Requirements: 5.1, 5.2, 5.3, 5.4, 5.5, 5.6, 5.7_

  - [ ]* 5.2 Write unit tests for Landing page accessibility and rendering
    - **Property 7: Landing page always accessible** — For any request to `/`, regardless of auth state, the page is accessible (not redirected)
    - Verify all sections render correctly
    - **Validates: Requirements 5.1, 4.4**

- [ ] 6. Checkpoint - Login and Landing pages complete
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 7. Profile page implementation
  - [ ] 7.1 Create Profile page with data fetching, form editing, and update handling
    - Create `frontend/src/app/profile/page.tsx`
    - On mount: fetch user profile via `GET /api/users/me` with auth token
    - Display loading indicator while fetching
    - Display error message with retry action if fetch fails
    - Render editable form fields for name (max 100 chars) and email (max 255 chars)
    - Display read-only fields: budget range, purchase history, wishlist, brand preferences, account creation date
    - Validate name (non-empty, max 100) and email (valid format) with inline errors before submit
    - On submit: call `PUT /api/users/me`, show success notification (visible 3+ seconds, dismissible)
    - On 409 conflict: display "Email already in use" error on email field
    - On server/network error: display error message, preserve unsaved form input
    - Use `react-hook-form` + `zod` for validation
    - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5, 6.6, 6.7, 6.8, 6.9, 8.3, 8.4_

  - [ ]* 7.2 Write property tests for profile update round-trip (Property 4)
    - **Property 4: Profile update round-trip** — For any valid name and unique email, updating via PUT and reading via GET returns the updated values
    - **Validates: Requirements 6.5**

  - [ ]* 7.3 Write unit tests for Profile page validation and error handling
    - Test empty name validation, invalid email validation
    - Test success notification display and dismissal
    - Test error state preservation of form data
    - **Validates: Requirements 6.4, 6.7, 6.8, 8.3**

- [ ] 8. Integration wiring and session handling
  - [ ] 8.1 Wire AuthContext token handling with API client and add auth interceptor
    - Update `frontend/src/lib/api.ts` to attach Authorization Bearer header from localStorage token on all requests
    - Add response interceptor: on 401 from any API call, clear token, redirect to `/login`
    - Handle post-login redirect to originally requested URL (stored during route guard redirect)
    - _Requirements: 2.5, 4.6, 8.2_

  - [ ]* 8.2 Write property test for logout clears state (Property 10)
    - **Property 10: Logout clears authentication state** — For any authenticated user who triggers logout, the token is removed from localStorage and auth state resets
    - **Validates: Requirement 2.5**

- [ ] 9. Final checkpoint - All features integrated
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation
- Property tests validate universal correctness properties from the design document
- Unit tests validate specific examples and edge cases
- Backend uses Python (FastAPI, Hypothesis for property tests)
- Frontend uses TypeScript (Next.js, fast-check for property tests)
- Existing shadcn/ui components (button, card, input) are available; additional ones may need `shadcn add`

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1"] },
    { "id": 1, "tasks": ["1.2", "1.5"] },
    { "id": 2, "tasks": ["1.3", "1.4"] },
    { "id": 3, "tasks": ["1.6", "3.1"] },
    { "id": 4, "tasks": ["3.2", "4.1", "5.1"] },
    { "id": 5, "tasks": ["3.3", "4.2", "5.2"] },
    { "id": 6, "tasks": ["7.1"] },
    { "id": 7, "tasks": ["7.2", "7.3", "8.1"] },
    { "id": 8, "tasks": ["8.2"] }
  ]
}
```
