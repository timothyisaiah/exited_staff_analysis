# Exited Staff Analysis

A Streamlit app to visualize and analyze exited staff data: track exits, backup status, backup location, and manager access.

## Features

- **File upload**: CSV or Excel (`.xlsx`/`.xls`)
- **Total exits**: Count of all exited staff in the file
- **Backup status**: Whether data is backed up; breakdown by location (e.g. BOX, user's PC)
- **No backup record**: Count of records with no/unknown backup information
- **Manager access**: Who has access to their data; count with vs without manager info
- **Location analysis**: Exits by location
- **Records needing attention**: Table and CSV download of staff with missing backup or manager info

## Expected columns

The app detects columns by name (partial match). Your file should include:

- **Current location of backed up data** (or column name containing "backed up" / "backup")
- **Manager that has access** (or "manager" / "access")
- **Location** (optional, for location analysis)
- **Full Name**, **Workday Employee ID** (optional, for display and export)

## Run the app

```bash
pip install -r requirements.txt
streamlit run app.py
```

Then open the URL shown in the terminal (usually http://localhost:8501) and upload your file.
