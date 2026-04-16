# Auth Testing Playbook for Emergent Google OAuth + JWT

## Credentials
- Admin: admin@example.com / admin123
- JWT: Bearer token in localStorage
- Google OAuth: session_token cookie + Bearer header fallback

## Test Steps
1. Test JWT login: POST /api/auth/login
2. Test Google OAuth callback: GET /api/auth/google/callback?session_id=xxx
3. Test /api/auth/me with both token types
4. Test protected routes redirect to login
5. Test agent CRUD with auth
