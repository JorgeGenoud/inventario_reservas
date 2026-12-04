from src.visualization.colors import contrast_text_color, hex_to_rgb


def test_hex_to_rgb_and_contrast_text_color_for_light_and_dark_colors() -> None:
    assert hex_to_rgb("#FFFFFF") == (255, 255, 255)
    assert contrast_text_color("#FFFFFF") == "black"
    assert hex_to_rgb("#000000") == (0, 0, 0)
    assert contrast_text_color("#000000") == "white"


def test_hex_to_rgb_keeps_fallback_for_invalid_colors() -> None:
    assert hex_to_rgb("not-a-color") == (165, 165, 165)
