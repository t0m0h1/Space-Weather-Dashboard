# Space Weather Dashboard (Flask)

A small Flask app that fetches recent solar flare and geomagnetic (Kp index) data,
displays a simple severity alert, and allows CSV export.

## Setup
1. Copy `.env.example` to `.env` and set `NASA_API_KEY` if you have one.
2. Create a virtualenv, install requirements:
   ```
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```
3. Run:
   ```
   flask run
   ```
4. Visit http://localhost:5000

Notes:
- Uses NASA DONKI and NOAA SWPC public feeds. If feeds are unavailable, the app uses sample data.
- CSV export available at `/export.csv`.
