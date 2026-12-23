"""Editable colour palette and typography for the vintage travel-magazine UI."""

from pathlib import Path
from base64 import b64encode
import streamlit as st

ASSETS = Path(__file__).resolve().parent / "assets"
PAPER = "#F8F0E3"
INK = "#392B24"
TERRACOTTA = "#9C432B"
MUTED = "#776459"
BORDER = "#D8C4AE"


def apply_theme():
    font = ASSETS / "CormorantGaramond.ttf"
    if font.exists():
        encoded = b64encode(font.read_bytes()).decode("ascii")
        fontface = (
            "@font-face{font-family:'Cormorant Garamond';src:url(data:font/ttf;base64,"
            + encoded
            + ") format('truetype');font-weight:300 700;font-style:normal;}"
        )
    else:
        fontface = ""
    st.markdown(
        f"""
<style>
{fontface}
:root{{--paper:{PAPER};--ink:{INK};--accent:{TERRACOTTA};--muted:{MUTED};--border:{BORDER}}}
.stApp{{background:var(--paper)}}
.block-container{{max-width:1210px;padding:2.8rem 2.8rem 3rem}}
h1,h2,h3,.brand,.hero-title{{font-family:'Cormorant Garamond',Georgia,serif !important;font-weight:700!important;color:var(--ink)}}
.brand{{font-size:2rem;letter-spacing:.12em;padding-bottom:1rem;border-bottom:1px solid var(--border);margin-bottom:2.5rem}}
.hero-title{{font-size:clamp(3rem,5.1vw,5.2rem);line-height:.96;color:var(--accent);margin:1.1rem 0 1.6rem}}
.hero-image{{width:100%;height:auto;display:block;object-fit:contain}}
[data-testid="stMetric"]{{background:#FFF9F0;border:1px solid var(--border);padding:1rem;border-radius:10px}}
[data-testid="stVerticalBlockBorderWrapper"]{{background:#FFF9F0;border:1px solid var(--border);border-radius:10px}}
[data-testid="stButton"] button[kind="primary"],[data-testid="stFormSubmitButton"] button{{font-weight:600;border-radius:5px;padding:.7rem 1.2rem}}
.caption{{color:var(--muted);font-size:.9rem}}
@media(max-width:600px){{.block-container{{padding:1.6rem 1rem}}.brand{{font-size:1.7rem;margin-bottom:1rem}}.hero-title{{font-size:3.4rem}}}}
</style>
""",
        unsafe_allow_html=True,
    )
