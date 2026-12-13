# S16 Streamlit application

## Setup

Create or activate a Python 3.10 or later environment, then install the dependencies from the repository root:

```bash
python -m pip install -r S16_Streamlit_App/requirements.txt
```

## Run

```bash
python -m streamlit run S16_Streamlit_App/app.py
```

Open the local browser URL reported by Streamlit. Streamlit does not guarantee that a particular port is available.

## Stop

Press `Ctrl+C` in the terminal running Streamlit.

## Troubleshooting

- If Streamlit is not recognised, ensure the active environment has Streamlit installed.
- If the CSV is not found, verify that `data/training_results.csv` exists beside `app.py`.
- If plotting or statistical imports fail, reinstall the dependencies from `requirements.txt`.
- If browser access fails, copy the exact local URL printed in the terminal.
