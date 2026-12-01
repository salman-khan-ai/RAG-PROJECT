// Runtime configuration. Edit this file on the server; no rebuild needed.
// A relative path keeps the frontend and API on the same origin (no CORS, no hostnames).
// Use a full URL (https://api.example.com/api/v1) only if the API lives on another domain.
window.APP_CONFIG = {
    API_BASE_URL: "http://127.0.0.1:8000",
    REQUEST_TIMEOUT_MS: 120000
};