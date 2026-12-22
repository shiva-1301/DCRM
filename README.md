# DCRM Fault Diagnostics

Web application for Dynamic Contact Resistance Measurement (DCRM) analysis of EHV circuit breakers. Engineers upload a DCRM test file and get a fault classification (**healthy**, **main contact fault** or **arcing contact fault**) with class probabilities and interactive waveforms. Engineer validation feeds confirmed results back into model retraining.

## Features

- **Fault classification**: Random Forest on 24 features extracted from coil current, contact travel, resistance and DCRM current.
- **Waveform analysis**: combined and per-channel zoomable charts for every test.
- **Human-in-the-loop retraining**: engineers confirm or correct each prediction; corrections retrain the model.
- **History and reports**: every result stored per engineer, with downloadable reports.
- **Graph Plotter**: separate React app for multi-file comparison, embedded full screen.
- **SOS requests**, **Field Advisor** chat assistant and engineer **Interactions**.
- **Admin panel**: personnel management and a system-wide prediction log.

## Requirements

- Python 3.10+
- MongoDB (local or a connection URI)
- Node.js 18+ (only for the Graph Plotter)

## Setup

```bash
git clone https://github.com/shiva-1301/DCRM.git
cd DCRM

# Python environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Linux / macOS
pip install -r requirements.txt

# Configuration
copy .env.example .env         # Windows
# cp .env.example .env         # Linux / macOS
```

Edit `.env` and set at least `SECRET_KEY` and `MONGODB_URI`.

## Run

```bash
python app.py
```

Open http://localhost:5000 and sign in with the admin account from `.env` (default `admin` / `admin123`, change it under **Settings** after the first sign-in).

On first start the model is trained from the sample files in `data/`, and the model files (`dcrm_model.pkl`, `dcrm_scaler.pkl`, `dcrm_training_dataset.npz`) are created locally. They are gitignored.

The server listens on `127.0.0.1:5000` by default. Set `FLASK_ENV=development` in `.env` for auto-reload and the debugger while developing, and `HOST` / `PORT` to change the address.

### Graph Plotter (optional)

The **Graph Plotter** page embeds the React app from `graph_plotter/` on port 5173:

```bash
cd graph_plotter
npm install
npm run dev
```

If the project path contains `&` (npm scripts break on it on Windows), run Vite directly: `node node_modules/vite/bin/vite.js`.

## Deploy (Render)

`render.yaml` defines a Render web service that runs `gunicorn wsgi:app`. Create a Blueprint from this repository on Render and set `MONGODB_URI` (for example a MongoDB Atlas URI) and `DEFAULT_ADMIN_PASSWORD`; `SECRET_KEY` is generated for you. The Graph Plotter is a separate Vite app and is not part of this service.

## Project structure

```
├── app.py                 Flask app: routes, ML inference, retraining, reports
├── wsgi.py                Production entrypoint (gunicorn wsgi:app)
├── database.py            MongoDB models and helpers
├── backend/               SOS blueprint and its database/security helpers
├── ml/
│   ├── utils/features.py  24-feature extraction from a DCRM test file
│   └── training/          Offline training script
├── templates/             Jinja2 pages (components/ holds the shared sidebar)
├── static/                style.css design system and sidebar script
├── data/                  Labelled sample files used to bootstrap the model
├── 402/ 407/ 410/         Sample DCRM test files for trying the app
└── graph_plotter/         React + Vite + Plotly comparison tool
```

## Sample data

Try the analysis with any CSV in `402/`, `407/` or `410/`, or the Hyderabad SS test files in `graph_plotter/`.

---

Smart India Hackathon, PS ID SIH25189 · Team Los Voltajeros
