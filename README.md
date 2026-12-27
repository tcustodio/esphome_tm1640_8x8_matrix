# ESPHome TM1640 8x8 Matrix

This external component provides support for Wemos-style 8x8 TM1640 LED matrices.

## Demo

![TM1640 8x8 matrix demo](docs/demo.gif)

## 8x8 matrix

The matrix uses the Wemos shield pinout:

- CLK: D5 / GPIO14
- DIN: D7 / GPIO13

Reference: [WEMOS Matrix LED Shield Arduino Library](https://github.com/wemos/WEMOS_Matrix_LED_Shield_Arduino_Library)

```yaml
text_sensor:
  - platform: homeassistant
    id: matrix_message
    entity_id: input_text.matrix_message

display:
  - platform: tm1640_8x8_matrix
    id: matrix
    clk_pin: D5
    dio_pin: D7
    intensity: 5
    orientation: 180  # 0, 90, 180, or 270 degrees
    scroll_interval: 100ms
    update_interval: 100ms
    lambda: |-
      it.scroll(id(matrix_message).state.c_str());
```

## Matrix lambda API

```cpp
it.clear();
it.dot(x, y, true);       // Set a pixel. X and Y both range from 0 to 7.
it.dot(x, y, false);      // Clear a pixel.
it.set_row(y, 0xFF);      // Set one row to a bitmap.
it.smile();               // Built-in smile icon.
it.sad();                 // Built-in sad icon.
it.heart();               // Built-in heart icon.
it.scroll("Hello");       // Horizontally scroll text.
it.stop_scroll();
```

The matrix text renderer supports ASCII, `%`, Portuguese/Latin diacritic
characters, `º`, and `°`. Diacritics are converted to their unaccented ASCII
equivalent because the 5×7 font has no accented glyphs. Unsupported Unicode
characters are removed.

Glyphs use variable widths with tracking. Narrow characters such as `1`, `i`,
and `l` reserve less space, while `M`, `W`, `m`, and `w` reserve more.
Common overhang pairs such as `f` followed by a letter or digit, `r`
followed by a vowel, and `l` or `j` following an alphanumeric character,
use one fewer tracking column.
Uppercase `F`, `J`, `L`, `P`, and `T` also use tighter tracking before
lowercase letters; `T` removes an additional column before short lowercase
letters, except tall lowercase letters such as `b`, `h` and `k`.

## Debug font bitmaps

Run the font decoder from the repository root:

```bash
python3 tools/debug_font.py --char A --char 1 --char g
python3 tools/debug_font.py --text "19 30%"
python3 tools/debug_font.py --all
```

## Edit a font glyph

Run the interactive terminal editor:

```bash
python3 tools/edit_font.py A
python3 tools/edit_font.py g --source components/tm1640_8x8_matrix/tm1640_8x8_matrix.cpp
python3 tools/edit_font.py '('
python3 tools/edit_font.py ')'
python3 tools/edit_font.py --ascii 40
python3 tools/edit_font.py --ascii 41
```

Use arrow keys to move the cursor, Space to toggle a pixel, `R` to reset,
`S` to save, and `C` or Ctrl+C to cancel.

## Preview text layout

Render a text string as an 8x8 matrix without flashing hardware:

```bash
python3 tools/preview_text.py "19ºC 30%"
python3 tools/preview_text.py "Hello, world!"
```

The 8x8 buffer is a one-byte-per-row bitmap. A custom bitmap can be installed
from a lambda with:

```cpp
static const uint8_t bitmap[8] = {
  0b00111100,
  0b01000010,
  0b10100101,
  0b10000001,
  0b10100101,
  0b10011001,
  0b01000010,
  0b00111100,
};
it.set_bitmap(bitmap);
```
