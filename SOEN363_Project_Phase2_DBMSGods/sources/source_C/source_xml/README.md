# Source C (XML)

Needs `reference/` next to this folder.

```
pip install -r ../requirements.txt
python generate_xml_source.py
python profile_xml.py
python clean_xml_source.py
python check_planted_defects.py
```

Cleaned data ends up in `out/clean/`.

The supplied XML files can be cleaned with Python 3.7 and pandas 1.3.5 using the requirements above. The generator requires Python 3.9+ and is only needed to regenerate synthetic raw files; it is not needed to clean or integrate the supplied files.
