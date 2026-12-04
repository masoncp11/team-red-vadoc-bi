"""Builds app/index.html (the live scorecard) from the raw eVA files.
Run from the repo root:  python app/prep_data.py && python app/build_page.py
"""
import os
H = os.path.dirname(os.path.abspath(__file__))
css = open(os.path.join(H, "styles.css")).read()
body = open(os.path.join(H, "page_template.html")).read()
data = open(os.path.join(H, "data.json")).read()
open(os.path.join(H, "index.html"), "w").write(body.replace("__CSS__", css).replace("__DATA__", data))
print("wrote app/index.html")
