# Source A TXT cleaning script

Extract the ZIP inside `SOEN363_Project_Phase2_DBMSGods/sources/source_A/`, beside the existing `data` and `cleaned` directories. Open a terminal in that folder and run `python clean_source_a.py` (or `py clean_source_a.py` on Windows). Use Python 3.7 or newer. Install the time zone dependencies with `python -m pip install -r sources/source_A/requirements.txt` from the Phase 2 folder.

The script reads `data/raw/source_A_europe/`, interprets local timestamps in Europe/Dublin, and honors explicit UTC offsets during the repeated autumn hour. It writes `rebuilt/source_A.json` and `rebuilt/source_A.quarantine.json`. The repository's integration input is `cleaned/source_A.json`.

Tested with the Source A inputs at commit `99fa00a`. The rebuilt export matched the committed JSON with identical parsed content, with 7,753 accepted records and 204 quarantined.

From the Phase 2 folder, run `python sources/source_A/clean_source_a.py`. The default output remains in `rebuilt` so you can compare it before replacing the integration input. To rebuild that input directly, run `python sources/source_A/clean_source_a.py --output sources/source_A/cleaned/source_A.json`. Only Source A is run by this entry point; the unused B/C/D configuration entries do not describe our team sources.
