# MusicWave — Full-Stack Music Streaming Web App

A modern, dark-themed music streaming platform built with **HTML5, CSS3, JavaScript** and a **Python Flask + SQLAlchemy** backend.

## Features
- **Authentication**: Registration, login, logout, Werkzeug password hashing, Flask-Login sessions, CSRF protection.
- **Music Streaming**: SQLite/SQLAlchemy song catalog, live search, category/language/genre filtering, HTTP `Range` byte-streaming for audio seeking.
- **Library**: Favorites, custom playlists (create, rename, delete, add/remove songs), and recently played history.
- **User Profile**: View listening stats, update profile, upload avatar, and save browser playback preferences.
- **Admin Dashboard**: Protected `/admin` panel for uploading audio/covers, managing songs, artists, albums, and viewing stats.

## Installation & Running Locally
```powershell
# 1. Install dependencies
pip install -r requirements.txt

# 2. Initialize / upgrade database
$env:FLASK_APP="run.py"
flask db upgrade

# 3. Run the Flask server
python run.py
```
Open `http://127.0.0.1:5000` in your browser.

Default seeded admin credentials (override via `.env`):
- Email: `admin@musicwave.local`
- Password: `Admin@12345`

## Running Tests
```powershell
pytest -v
```
