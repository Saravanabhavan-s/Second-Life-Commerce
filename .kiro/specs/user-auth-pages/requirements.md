# Requirements Document

## Introduction

This document specifies the requirements for adding user authentication and three new pages to the Second Life Commerce frontend application. The feature introduces a Login page for credential-based authentication, a public Landing page for unauthenticated visitors, and a User Profile page for authenticated users. It also establishes session-based authentication using JWT tokens, route protection for authenticated pages, and profile management capabilities.

## Glossary

- **Auth_System**: The combined frontend and backend authentication subsystem responsible for credential verification, token issuance, session management, and route protection.
- **Login_Page**: The frontend page at `/login` that presents a form for email/password authentication.
- **Landing_Page**: The public-facing frontend page at `/` that showcases the platform to all visitors regardless of authentication state.
- **Profile_Page**: The authenticated frontend page at `/profile` where users view and edit their profile information.
- **AuthContext**: The React context provider that manages authentication state (current user, token, loading states) across the frontend application.
- **Route_Guard**: The Next.js middleware that intercepts requests to protected routes and enforces authentication.
- **JWT_Token**: A JSON Web Token issued by the backend containing the user ID, email, name, and expiration timestamp, signed with a server secret.
- **Protected_Route**: A frontend route that requires a valid authentication token to access (e.g., `/dashboard`, `/profile`, `/returns/*`).
- **Public_Route**: A frontend route accessible without authentication (e.g., `/`, `/login`).

## Requirements

### Requirement 1: User Login

**User Story:** As a user, I want to log in with my email and password, so that I can access authenticated features of the platform.

#### Acceptance Criteria

1. WHEN a user submits valid email and password credentials, THE Auth_System SHALL authenticate the user and return a JWT_Token along with the user identity (id, name, email).
2. WHEN a user submits an email that does not match any existing account or a password that does not match the stored hash, THE Auth_System SHALL reject the request with a 401 status and the error message "Invalid email or password".
3. WHEN the Login_Page is rendered, THE Login_Page SHALL display a form with an email text input, a masked password input, and a submit button.
4. WHEN a user submits the login form with an empty email or an email that does not conform to standard email format (requiring at minimum a non-empty local part, an "@" character, and a non-empty domain with a dot separator), THE Login_Page SHALL display a validation error message adjacent to the email field without making an API request.
5. WHEN a user submits the login form with an empty password field, THE Login_Page SHALL display a validation error message adjacent to the password field without making an API request.
6. WHEN a login request succeeds, THE AuthContext SHALL store the JWT_Token in localStorage and update the application state with the authenticated user data.
7. WHEN a login request succeeds, THE Login_Page SHALL redirect the user to `/dashboard`.
8. WHEN an already-authenticated user navigates to `/login`, THE Login_Page SHALL redirect the user to `/dashboard`.
9. WHILE a login request is in progress, THE Login_Page SHALL disable the submit button and display a loading indicator until a response is received or the request times out within 30 seconds.
10. WHEN the Login_Page is rendered and no login request is in progress, THE Login_Page SHALL keep the submit button enabled and focusable.

### Requirement 2: Session Management

**User Story:** As a user, I want my session to persist across page refreshes, so that I do not need to log in repeatedly.

#### Acceptance Criteria

1. WHEN the application loads and a JWT_Token exists in localStorage, THE AuthContext SHALL validate the token by calling `GET /api/auth/me`.
2. WHEN the token validation call returns a valid user, THE AuthContext SHALL set the authenticated state with the user data (id, name, email).
3. WHEN the token validation call returns a 401 response, THE AuthContext SHALL clear the stored token from localStorage and set the authentication state to unauthenticated.
4. WHEN the application loads and no JWT_Token exists in localStorage, THE AuthContext SHALL immediately set the authentication state to unauthenticated without making an API call.
5. WHEN a user triggers logout, THE AuthContext SHALL clear the JWT_Token from localStorage, reset the authentication state to unauthenticated, and redirect the user to `/login`.
6. WHILE the AuthContext is validating the session token on application load, THE AuthContext SHALL expose a loading state (`isLoading = true`) to consuming components.
7. IF the token validation call fails due to a network error, THEN THE AuthContext SHALL clear the stored token from localStorage and set the authentication state to unauthenticated.

### Requirement 3: Token Integrity and Expiration

**User Story:** As a system operator, I want authentication tokens to be secure and time-limited, so that unauthorized access is prevented.

#### Acceptance Criteria

1. THE Auth_System SHALL sign all JWT_Tokens with a server-side secret key using an HMAC-based cryptographic algorithm.
2. THE JWT_Token SHALL contain the user ID (sub), email, name, issued-at timestamp (iat), and expiration timestamp (exp), where exp is set to 24 hours after iat.
3. WHEN a JWT_Token has passed its expiration timestamp, THE Auth_System SHALL reject requests using that token with a 401 status and a response body indicating the token has expired.
4. THE Auth_System SHALL never include the password hash or plaintext password in any API response or token payload.
5. IF a JWT_Token has an invalid or tampered signature, THEN THE Auth_System SHALL reject requests using that token with a 401 status and a response body indicating an invalid token.

### Requirement 4: Route Protection

**User Story:** As a system operator, I want protected pages to be inaccessible to unauthenticated users, so that sensitive data is secure.

#### Acceptance Criteria

1. WHEN a user without a valid JWT_Token in localStorage requests a Protected_Route, THE Route_Guard SHALL redirect the request to `/login`.
2. WHEN a user with a valid, non-expired JWT_Token requests a Protected_Route, THE Route_Guard SHALL allow access to the requested page.
3. THE Route_Guard SHALL treat `/dashboard`, `/profile`, and `/returns/*` as Protected_Routes.
4. THE Route_Guard SHALL treat `/` and `/login` as Public_Routes accessible without authentication.
5. IF a user possesses a JWT_Token that is expired or malformed, THEN THE Route_Guard SHALL treat the user as unauthenticated and redirect the request to `/login`.
6. WHEN an unauthenticated user is redirected to `/login`, THE Route_Guard SHALL preserve the originally requested URL so that the Auth_System can redirect back to it after successful login.
7. THE Route_Guard SHALL treat any route not explicitly listed as a Protected_Route or Public_Route as a Public_Route by default.

### Requirement 5: Landing Page

**User Story:** As a visitor, I want to see a public landing page that explains the platform, so that I can understand the value before signing up.

#### Acceptance Criteria

1. THE Landing_Page SHALL be accessible at the root URL `/` regardless of the user's authentication state.
2. THE Landing_Page SHALL display a hero section containing a headline, a subheadline describing the platform's value proposition, and a call-to-action link that navigates to `/login`.
3. THE Landing_Page SHALL display a features section presenting at least 3 distinct platform capabilities including AI grading, circular economy, and sustainability, each with a visible title and brief description.
4. THE Landing_Page SHALL display a "how it works" section containing at least 3 ordered steps that describe the return pipeline process from submission to outcome.
5. THE Landing_Page SHALL display platform statistics showing numeric values for total returns processed, products recovered, and CO2 saved.
6. WHILE the Landing_Page is fetching platform statistics, THE Landing_Page SHALL display a loading indicator in place of the statistics values.
7. IF the platform statistics cannot be retrieved from the backend, THEN THE Landing_Page SHALL display a fallback message indicating the data is unavailable.

### Requirement 6: User Profile View and Edit

**User Story:** As an authenticated user, I want to view and edit my profile information, so that I can keep my account details current.

#### Acceptance Criteria

1. WHEN an authenticated user navigates to `/profile`, THE Profile_Page SHALL fetch and display the full user profile including name, email, budget range, preferences, and account creation date.
2. WHILE the Profile_Page is fetching user profile data, THE Profile_Page SHALL display a loading indicator until the data is retrieved or the request fails.
3. THE Profile_Page SHALL present editable form fields for name (maximum 100 characters) and email (maximum 255 characters), and display budget range, purchase history, wishlist, and brand preferences as read-only information.
4. WHEN a user submits a profile update with a name that is empty or contains only whitespace, or with an email that does not match a valid email format, THE Profile_Page SHALL display a validation error on the relevant field without making an API request.
5. WHEN a user submits a valid profile update (non-empty name of 1 to 100 characters, valid email format), THE Auth_System SHALL persist the changes and return the updated user data.
6. WHEN a user submits a profile update with an email already in use by another account, THE Auth_System SHALL reject the update with a 409 status and the message "Email already in use".
7. WHEN a profile update succeeds, THE Profile_Page SHALL display the updated data in the form fields and show a success notification that remains visible for at least 3 seconds or until dismissed by the user.
8. WHEN a profile update fails due to a server or network error, THE Profile_Page SHALL display an error message indicating the failure and preserve the user's unsaved input in the form fields.
9. IF the profile data fetch on page load fails, THEN THE Profile_Page SHALL display an error message indicating that profile data could not be loaded and offer a retry action.

### Requirement 7: Password Security

**User Story:** As a system operator, I want passwords to be stored securely, so that user credentials are protected even if the database is compromised.

#### Acceptance Criteria

1. THE Auth_System SHALL store user passwords as bcrypt hashes with a cost factor of 12.
2. THE Auth_System SHALL never store, log, or return plaintext passwords in any system output including API responses, log files, and error messages.
3. WHEN validating credentials, THE Auth_System SHALL compare the submitted password against the stored bcrypt hash using a constant-time comparison.
4. THE Auth_System SHALL enforce a minimum password length of 8 characters and a maximum of 72 characters (aligning with bcrypt's input byte limit).
5. IF a user submits a password shorter than 8 characters or longer than 72 characters, THEN THE Auth_System SHALL reject the request with a validation error.

### Requirement 8: Error Handling

**User Story:** As a user, I want clear error feedback during authentication and profile management, so that I can understand and resolve issues.

#### Acceptance Criteria

1. IF the backend does not respond within 10 seconds during a login attempt, THEN THE Login_Page SHALL display a connection error message above the login form indicating that the server could not be reached.
2. WHEN an authenticated API request returns a 401 due to an expired token, THE AuthContext SHALL clear the JWT_Token from localStorage, reset the authentication state to unauthenticated, and redirect the user to `/login`.
3. IF the name field is empty or the email field is empty or has an invalid format on the Profile_Page edit form, THEN THE Profile_Page SHALL display inline validation errors adjacent to the invalid fields without making an API request.
4. IF the Profile_Page receives a server error response (status 500) during a profile update, THEN THE Profile_Page SHALL display an error message indicating the update failed and preserve the user's entered form data.
5. WHEN the Login_Page displays a connection error, THE Login_Page SHALL keep the submitted email value in the email field so the user can retry without re-entering credentials.
