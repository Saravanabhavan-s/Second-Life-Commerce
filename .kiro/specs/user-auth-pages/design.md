# Design Document: User Auth Pages

## Overview

This feature adds three new pages to the Second Life Commerce frontend: a Login page for user authentication, a public Landing page that showcases the platform to unauthenticated visitors, and a User Profile page where authenticated users can view and edit their information.

The current application has no authentication — users are fetched via `GET /api/users` and there is no session management. This design introduces a lightweight session-based authentication flow using email/password credentials, a new public entry point for the application, and route protection for authenticated-only pages (Dashboard, Returns, Profile).

The backend already has a `User` model with `id`, `name`, `email`, `budget_min`, `budget_max`, and various preference fields. The authentication layer will extend this model with a `password_hash` column and expose new API endpoints for login, logout, session validation, and profile management.

## Architecture

```mermaid
graph TD
    subgraph Frontend ["Next.js Frontend (App Router)"]
        LP[Landing Page<br/>/]
        LOGIN[Login Page<br/>/login]
        DASH[Dashboard<br/>/dashboard]
        PROFILE[Profile Page<br/>/profile]
        RETURNS[Returns Pages<br/>/returns/*]
        AUTH_CTX[AuthContext Provider]
        AUTH_GUARD[Route Protection Middleware]
    end

    subgraph Backend ["FastAPI Backend"]
        AUTH_ROUTER[Auth Router<br/>/api/auth/*]
        USER_ROUTER[Users Router<br/>/api/users/*]
        RETURNS_ROUTER[Returns Router<br/>/api/returns/*]
        AUTH_SVC[Auth Service]
        DB[(SQLite Database)]
    end

    LP -->|Public| Frontend
    LOGIN -->|POST credentials| AUTH_ROUTER
    AUTH_ROUTER --> AUTH_SVC
    AUTH_SVC --> DB
    AUTH_CTX -->|Session token| AUTH_ROUTER
    AUTH_GUARD -->|Validates session| AUTH_CTX
    DASH --> AUTH_GUARD
    PROFILE --> AUTH_GUARD
    RETURNS --> AUTH_GUARD
    PROFILE -->|GET/PUT user data| USER_ROUTER
    USER_ROUTER --> DB
```

## Sequence Diagrams

### Login Flow

```mermaid
sequenceDiagram
    participant U as User (Browser)
    participant FE as Next.js Frontend
    participant BE as FastAPI Backend
    participant DB as SQLite DB

    U->>FE: Navigate to /login
    FE->>U: Render Login form
    U->>FE: Submit email + password
    FE->>BE: POST /api/auth/login {email, password}
    BE->>DB: Query user by email
    DB-->>BE: User record (with password_hash)
    BE->>BE: Verify password against hash
    alt Valid credentials
        BE->>BE: Generate session token (JWT)
        BE-->>FE: 200 {token, user: {id, name, email}}
        FE->>FE: Store token in AuthContext + localStorage
        FE->>U: Redirect to /dashboard
    else Invalid credentials
        BE-->>FE: 401 {detail: "Invalid email or password"}
        FE->>U: Display error message
    end
```

### Route Protection Flow

```mermaid
sequenceDiagram
    participant U as User (Browser)
    participant MW as Next.js Middleware
    participant FE as Frontend Page
    participant BE as FastAPI Backend

    U->>MW: Request /dashboard
    MW->>MW: Check for auth token in cookies
    alt Token exists
        MW->>FE: Allow access, render page
        FE->>BE: API calls with Authorization header
        BE-->>FE: Protected data
    else No token
        MW->>U: Redirect to /login
    end
```

### Profile Update Flow

```mermaid
sequenceDiagram
    participant U as User (Browser)
    participant FE as Profile Page
    participant BE as FastAPI Backend
    participant DB as SQLite DB

    U->>FE: Navigate to /profile
    FE->>BE: GET /api/users/me (with auth token)
    BE->>DB: Query user by token subject
    DB-->>BE: Full user record
    BE-->>FE: User profile data
    FE->>U: Render profile form (pre-filled)
    U->>FE: Edit name/email, submit
    FE->>BE: PUT /api/users/me {name, email}
    BE->>DB: Update user record
    DB-->>BE: Updated user
    BE-->>FE: 200 {updated user data}
    FE->>U: Show success toast
```

## Components and Interfaces

### Component 1: AuthContext Provider

**Purpose**: Manages authentication state across the application. Provides current user data, login/logout functions, and loading states to all child components.

```typescript
interface AuthContextValue {
  user: AuthUser | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
}

interface AuthUser {
  id: string;
  name: string;
  email: string;
}
```

**Responsibilities**:
- Store and retrieve auth token from localStorage
- Provide user data to consuming components
- Handle login API call and token persistence
- Handle logout (clear token, reset state)
- Validate session on app initialization (call `/api/auth/me`)

### Component 2: Login Page (`/login`)

**Purpose**: Presents a login form with email and password fields. Handles form validation, submission, and error display.

```typescript
interface LoginFormData {
  email: string;
  password: string;
}

// Zod validation schema
const loginSchema = z.object({
  email: z.string().email("Please enter a valid email"),
  password: z.string().min(1, "Password is required"),
});
```

**Responsibilities**:
- Render email/password form using react-hook-form + zod
- Call `AuthContext.login()` on submit
- Display validation errors and API errors
- Redirect to `/dashboard` on success
- Redirect to `/dashboard` if already authenticated

### Component 3: Landing Page (`/`)

**Purpose**: Public-facing marketing page that showcases the Second Life Commerce platform. Accessible to all visitors (authenticated or not).

```typescript
interface LandingPageSection {
  hero: { headline: string; subheadline: string; ctaLink: string };
  features: FeatureCard[];
  stats: PlatformStat[];
  howItWorks: Step[];
}

interface FeatureCard {
  icon: LucideIcon;
  title: string;
  description: string;
}

interface PlatformStat {
  label: string;
  value: string;
  icon: LucideIcon;
}

interface Step {
  number: number;
  title: string;
  description: string;
}
```

**Responsibilities**:
- Display hero section with CTA to login or get started
- Showcase platform features (AI grading, circular economy, sustainability)
- Show platform statistics (can be static or fetched from public stats endpoint)
- "How it works" section explaining the return pipeline
- Navigation to `/login` for unauthenticated users

### Component 4: User Profile Page (`/profile`)

**Purpose**: Authenticated page where users can view and edit their profile information.

```typescript
interface ProfileFormData {
  name: string;
  email: string;
}

interface UserProfile {
  id: string;
  name: string;
  email: string;
  budget_min: number;
  budget_max: number;
  purchase_history: PurchaseEntry[];
  wishlist: string[];
  brand_preferences: string[];
  created_at: string;
}

const profileSchema = z.object({
  name: z.string().min(1, "Name is required").max(100),
  email: z.string().email("Please enter a valid email"),
});
```

**Responsibilities**:
- Fetch current user profile on mount
- Display editable form for name and email
- Show read-only info: budget range, preferences, account creation date
- Display purchase history and wishlist summary
- Handle form submission (PUT /api/users/me)
- Show success/error feedback

### Component 5: Route Protection (Next.js Middleware)

**Purpose**: Protects authenticated routes and redirects unauthenticated users to the login page.

```typescript
interface ProtectedRoutes {
  paths: string[];  // ["/dashboard", "/profile", "/returns"]
}

interface PublicRoutes {
  paths: string[];  // ["/", "/login"]
}
```

**Responsibilities**:
- Intercept requests to protected routes
- Check for auth token in cookies/headers
- Redirect to `/login` if no valid token
- Allow access to public routes without token
- Redirect authenticated users from `/login` to `/dashboard`

## Data Models

### Auth Token (JWT Payload)

```typescript
interface JWTPayload {
  sub: string;       // user ID (UUID)
  email: string;
  name: string;
  exp: number;       // expiration timestamp
  iat: number;       // issued at timestamp
}
```

**Validation Rules**:
- `sub` must be a valid UUID referencing an existing user
- `exp` must be in the future (token not expired)
- Token must be signed with the server's secret key

### Backend: User Model Extension

```python
# Addition to existing User model
class User(Base):
    # ... existing fields ...
    password_hash = Column(String(255), nullable=True)  # nullable for migration
```

**Validation Rules**:
- `password_hash` stores bcrypt-hashed password
- Nullable initially to support existing seed users (can login with any password during development)

### API Request/Response Models

```typescript
// POST /api/auth/login - Request
interface LoginRequest {
  email: string;
  password: string;
}

// POST /api/auth/login - Response
interface LoginResponse {
  token: string;
  user: {
    id: string;
    name: string;
    email: string;
  };
}

// GET /api/auth/me - Response
interface MeResponse {
  id: string;
  name: string;
  email: string;
}

// GET /api/users/me - Response (full profile)
interface UserProfileResponse {
  id: string;
  name: string;
  email: string;
  budget_min: number;
  budget_max: number;
  purchase_history: object[];
  wishlist: string[];
  brand_preferences: string[];
  created_at: string;
}

// PUT /api/users/me - Request
interface UpdateProfileRequest {
  name?: string;
  email?: string;
}

// PUT /api/users/me - Response
interface UpdateProfileResponse {
  id: string;
  name: string;
  email: string;
  updated_at: string;
}
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Valid credentials always produce a well-formed token

*For any* valid user with correct email and password, calling the login endpoint SHALL return a JWT token that contains the user's ID as `sub`, their email, their name, an `iat` timestamp, and an `exp` timestamp, and the token SHALL be verifiable with the server's secret key.

**Validates: Requirements 1.1, 3.1, 3.2**

### Property 2: Invalid credentials always produce 401

*For any* login attempt where the email does not match an existing user OR the password does not match the stored hash, the Auth_System SHALL return a 401 status with the message "Invalid email or password".

**Validates: Requirement 1.2**

### Property 3: Route protection denies unauthenticated and allows authenticated

*For any* Protected_Route and any request without a valid token, the Route_Guard SHALL redirect to `/login`. Conversely, *for any* Protected_Route and any request with a valid token, the Route_Guard SHALL allow access.

**Validates: Requirements 4.1, 4.2**

### Property 4: Profile update round-trip

*For any* valid name and valid email that is not already in use by another user, updating the profile via `PUT /api/users/me` and then reading it via `GET /api/users/me` SHALL return the updated name and email.

**Validates: Requirement 6.3**

### Property 5: Expired token enforcement

*For any* JWT token whose `exp` timestamp is in the past, all authenticated API endpoints SHALL reject the request with a 401 status.

**Validates: Requirements 3.3, 8.2**

### Property 6: Password never leaks

*For any* user in the system, the password hash and plaintext password SHALL never appear in any API response body or JWT token payload. Additionally, all stored passwords SHALL be valid bcrypt hashes with cost factor 12.

**Validates: Requirements 3.4, 7.1, 7.2**

### Property 7: Landing page always accessible

*For any* request to the root URL `/`, regardless of whether the request includes a valid authentication token or not, the Landing_Page SHALL be accessible (not redirected to login).

**Validates: Requirements 5.1, 4.4**

### Property 8: Duplicate email rejection

*For any* profile update where the submitted email already belongs to a different user, the Auth_System SHALL reject the update with a 409 status and the message "Email already in use".

**Validates: Requirement 6.4**

### Property 9: Login form rejects invalid email formats

*For any* string that is not a valid email format (missing @, missing domain, empty string), the Login_Page validation SHALL reject the input without making an API request.

**Validates: Requirement 1.4**

### Property 10: Logout clears authentication state

*For any* authenticated user who triggers logout, the JWT_Token SHALL be removed from localStorage and the authentication state SHALL reset to unauthenticated.

**Validates: Requirement 2.4**

## Error Handling

### Error Scenario 1: Invalid Credentials

**Condition**: User submits incorrect email or password on the login page
**Response**: Backend returns 401 with `{"detail": "Invalid email or password"}`. Frontend displays an inline error message below the form without revealing whether the email exists.
**Recovery**: User can retry with different credentials.

### Error Scenario 2: Expired Session Token

**Condition**: User's JWT token has expired while they are browsing
**Response**: Next API call returns 401. AuthContext clears the stored token and sets `isAuthenticated = false`.
**Recovery**: User is redirected to `/login` with a message indicating their session expired. After re-login, they return to the page they were on.

### Error Scenario 3: Profile Update Conflict (Duplicate Email)

**Condition**: User tries to change their email to one already in use
**Response**: Backend returns 409 with `{"detail": "Email already in use"}`. Frontend displays the error inline on the email field.
**Recovery**: User chooses a different email.

### Error Scenario 4: Network Failure During Login

**Condition**: Backend is unreachable when user attempts to login
**Response**: Fetch throws a network error. Frontend catches it and displays a generic "Unable to connect. Please try again." message.
**Recovery**: User retries when connection is restored.

## Testing Strategy

### Unit Testing Approach

- **AuthContext**: Test login/logout state transitions, token persistence, session validation
- **Login Form**: Test validation rules (empty fields, invalid email format), submission behavior
- **Profile Form**: Test pre-filling of data, validation, successful/failed updates
- **Route Protection**: Test redirect logic for authenticated/unauthenticated states

### Property-Based Testing Approach

**Property Test Library**: Hypothesis (Python backend) / fast-check (TypeScript frontend)

- **Backend auth**: For any valid user email and correct password, login always succeeds and returns a valid JWT
- **Token validation**: For any expired token, `/api/auth/me` always returns 401
- **Profile updates**: For any valid name/email combination, update succeeds and GET returns the updated values

### Integration Testing Approach

- Full login flow: Submit credentials → receive token → access protected route
- Full profile flow: Login → navigate to profile → edit → save → verify persistence
- Route guard: Attempt to access `/dashboard` without token → verify redirect to `/login`

## Security Considerations

- **Password Storage**: Passwords hashed with bcrypt (cost factor 12) — never stored in plaintext
- **JWT Secret**: Stored in environment variable, not committed to repository
- **Token Expiry**: JWT tokens expire after 24 hours; users must re-authenticate
- **HTTPS**: In production, all auth endpoints must be served over HTTPS
- **Rate Limiting**: Login endpoint should be rate-limited (e.g., 5 attempts per minute per IP) to prevent brute-force attacks
- **Token Storage**: Stored in localStorage for simplicity; HttpOnly cookies are a more secure alternative for production
- **Input Sanitization**: All user inputs validated on both frontend (zod) and backend (Pydantic) before processing
- **CORS**: Existing CORS config limits origins to localhost — production will need proper origin allowlisting

## Performance Considerations

- **Token Validation**: JWT is stateless — validation is a local crypto check, no DB round-trip needed per request
- **Session Hydration**: On app load, a single `GET /api/auth/me` call validates the session; subsequent navigation doesn't re-validate
- **Landing Page**: Purely static content with no API calls for fast initial load
- **Profile Page**: Single GET call on mount; updates are optimistic with rollback on failure

## Dependencies

### Frontend (new)
- No new npm packages required — existing stack covers all needs:
  - `react-hook-form` + `@hookform/resolvers` + `zod` for form handling
  - `lucide-react` for icons
  - shadcn/ui components (`button`, `card`, `input`, `label`) — some may need to be added via `shadcn add`

### Backend (new)
- `python-jose[cryptography]` — JWT token creation and verification
- `passlib[bcrypt]` — Password hashing with bcrypt
- `python-multipart` — Required for form data parsing (may already be present)

### Infrastructure
- New Alembic migration to add `password_hash` column to `users` table
- New `auth.py` router in `backend/app/routers/`
- New `auth_service.py` in `backend/app/services/`
