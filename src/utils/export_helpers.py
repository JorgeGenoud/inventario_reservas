from __future__ import annotations
import plotly.io as pio

def figure_to_png_bytes(fig, width: int = 1600, height: int = 1000, scale: int = 2):
    try:
        return pio.to_image(fig, format='png', width=width, height=height, scale=scale)
    except Exception:
        return None
