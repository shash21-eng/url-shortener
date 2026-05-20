# URL Shortener REST API

A lightweight REST API built with **Flask** and **SQLite** that shortens long URLs, tracks click analytics, and supports custom short codes.

## Features

- Shorten any URL to a compact 6-character code
- Custom short codes (e.g. `/api/shorten` → `mybrand`)
- Click tracking — see how many times each link was visited
- Full CRUD: create, list, inspect, and delete short URLs
- Auto-redirect with 302 on short URL visit

## Tech Stack

| Layer     | Technology        |
|-----------|-------------------|
| Backend   | Python 3, Flask   |
| Database  | SQLite (via `sqlite3`) |
| API Style | REST (JSON)       |

## Project Structure

```
url-shortener/
├── app.py           # All routes, DB logic, and app factory
├── requirements.txt
└── README.md
```

## Setup & Run

```bash
# 1. Clone & enter project
git clone https://github.com/YOUR_USERNAME/url-shortener.git
cd url-shortener

# 2. Create virtual environment
python3 -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the server
python app.py
# → Running on http://127.0.0.1:5000
```

## API Reference

### `POST /api/shorten` — Create a short URL

**Request body:**
```json
{
  "url": "https://www.example.com/some/very/long/path",
  "custom": "mycode"   // optional
}
```

**Response `201`:**
```json
{
  "short_code": "mycode",
  "short_url": "http://localhost:5000/mycode",
  "original_url": "https://www.example.com/some/very/long/path"
}
```

---

### `GET /api/urls` — List all URLs

**Response `200`:**
```json
[
  {
    "short": "mycode",
    "original": "https://www.example.com/...",
    "clicks": 14,
    "created": "2024-06-01T10:30:00"
  }
]
```

---

### `GET /api/urls/<short_code>` — Get one URL's stats

```bash
curl http://localhost:5000/api/urls/mycode
```

---

### `DELETE /api/urls/<short_code>` — Delete a short URL

```bash
curl -X DELETE http://localhost:5000/api/urls/mycode
```

---

### `GET /<short_code>` — Redirect

Visiting `http://localhost:5000/mycode` in a browser redirects to the original URL and increments the click counter.

## Example cURL Usage

```bash
# Shorten a URL
curl -X POST http://localhost:5000/api/shorten \
  -H "Content-Type: application/json" \
  -d '{"url": "https://flask.palletsprojects.com/en/3.0.x/quickstart/"}'

# List all
curl http://localhost:5000/api/urls

# Delete
curl -X DELETE http://localhost:5000/api/urls/abc123
```

## Key Implementation Details

- **Collision-free code generation** — generates codes in a loop, checking the DB until a unique code is found
- **Input validation** — rejects non-HTTP URLs and invalid custom codes before DB write
- **`sqlite3.IntegrityError` handling** — catches duplicate custom codes and returns a clean `409 Conflict`
- **Click counter** — updated atomically on every redirect using `UPDATE ... SET clicks = clicks + 1`
