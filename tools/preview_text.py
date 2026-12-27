#!/usr/bin/env python3

import argparse
import re
from pathlib import Path


DEFAULT_SOURCE = (
    Path(__file__).resolve().parents[1]
    / "components"
    / "tm1640_8x8_matrix"
    / "tm1640_8x8_matrix.cpp"
)


def parse_font(source: Path) -> dict[str, tuple[int, int, int, int, int]]:
    text = source.read_text(encoding="utf-8")
    start = text.find("static const uint8_t TM1640_8X8_FONT[][5]")
    if start < 0:
        raise ValueError("TM1640_8X8_FONT not found")

    table_start = text.find("{", start)
    table_end = text.find("};", table_start)
    if table_start < 0 or table_end < 0:
        raise ValueError("TM1640_8X8_FONT table is incomplete")

    table = text[table_start:table_end]
    entries = re.findall(
        r"\{([^{}]+)\}\s*,?\s*//\s*\((\d+)\)",
        table,
    )
    font = {}
    for values_text, ascii_text in entries:
        ascii_number = int(ascii_text)
        values = [
            int(value, 16)
            for value in re.findall(r"0x([0-9A-Fa-f]{2})", values_text)
        ]
        if len(values) == 5:
            font[chr(ascii_number)] = tuple(values)
    font["\u007F"] = parse_special_glyph(text, "TM1640_DEGREE_GLYPH", (0x06,0x09,0x09,0x06,0x00))
    font["\x80"] = parse_special_glyph(text, "TM1640_MICRO_GLYPH", (0x7C,0x40,0x40,0x40,0x78))
    font["\x81"] = parse_special_glyph(text, "TM1640_MULTIPLY_GLYPH", (0x42,0x24,0x18,0x24,0x42))
    font["\x82"] = parse_special_glyph(text, "TM1640_DIVIDE_GLYPH", (0x08,0x00,0x7F,0x00,0x08))
    font["\x83"] = parse_special_glyph(text, "TM1640_PLUS_MINUS_GLYPH", (0x08,0x08,0xFF,0x08,0x7F))
    font["\x84"] = parse_special_glyph(text, "TM1640_CHECK_GLYPH", (0x01,0x02,0x04,0x38,0x10))
    return font


def glyph_width(character: str, columns: tuple[int, int, int, int, int]) -> int:
    if character in "\x80\x81\x82\x83\x84":
        return 5
    if character == " ":
        return 2

    for column in range(4, -1, -1):
        if columns[column] != 0:
            return column + 1
    return 0


def parse_kerning_rules(source: str) -> list[tuple[str, str, int]]:
    match = re.search(
        r"static\s+const\s+KerningRule\s+TM1640_KERNING_RULES\[\]\s*=\s*\{(.*?)\n\};",
        source,
        re.DOTALL,
    )
    if not match:
        return []

    return [
        (left, right, int(offset))
        for left, right, offset in re.findall(
            r'\{\s*"([^"]*)"\s*,\s*"([^"]*)"\s*,\s*(\d+)\s*\}',
            match.group(1),
        )
    ]


def kerning_offset(left: str, right: str, rules: list[tuple[str, str, int]]) -> int:
    if not left or not right:
        return 0
    for left_characters, right_characters, offset in rules:
        if left in left_characters and right in right_characters:
            return offset
    return 0


def normalize_text(text: str) -> str:
    replacements = {
        "Á": "A", "À": "A", "Â": "A", "Ã": "A", "Ä": "A",
        "á": "a", "à": "a", "â": "a", "ã": "a", "ä": "a",
        "Ç": "C", "ç": "c",
        "É": "E", "È": "E", "Ê": "E", "Ë": "E",
        "é": "e", "è": "e", "ê": "e", "ë": "e",
        "Í": "I", "Ì": "I", "Î": "I", "Ï": "I",
        "í": "i", "ì": "i", "î": "i", "ï": "i",
        "Ó": "O", "Ò": "O", "Ô": "O", "Õ": "O", "Ö": "O",
        "ó": "o", "ò": "o", "ô": "o", "õ": "o", "ö": "o",
        "Ú": "U", "Ù": "U", "Û": "U", "Ü": "U",
        "ú": "u", "ù": "u", "û": "u", "ü": "u",
        "º": "\u007F", "°": "\u007F",
        "µ": "\x80", "×": "\x81", "÷": "\x82", "±": "\x83", "✓": "\x84",
    }
    return "".join(replacements.get(character, character) for character in text)


def parse_special_glyph(
    source: str,
    name: str,
    default: tuple[int, int, int, int, int],
) -> tuple[int, int, int, int, int]:
    match = re.search(
        rf"static\s+const\s+uint8_t\s+{name}\[5\]\s*="
        r"\s*\{([^{}]+)\}",
        source,
    )
    if not match:
        return default
    values = [
        int(value, 16)
        for value in re.findall(r"0x([0-9A-Fa-f]{2})", match.group(1))
    ]
    return tuple(values) if len(values) == 5 else default


def render_full_text(
    text: str,
    font: dict[str, tuple[int, int, int, int, int]],
    kerning_rules: list[tuple[str, str, int]],
) -> tuple[list[list[bool]], list[str]]:
    text = normalize_text(text)
    character_layout = []
    total_width = 0

    for character_index, character in enumerate(text):
        if character == "\u007F":
            columns = font["\u007F"]
        elif character in font:
            columns = font[character]
        else:
            columns = font.get(" ", (0, 0, 0, 0, 0))

        width = glyph_width(character, columns)
        display_character = {
            "\u007F": "º",
            "\x80": "µ",
            "\x81": "×",
            "\x82": "÷",
            "\x83": "±",
            "\x84": "✓",
        }.get(character, character)
        character_layout.append(
            f"{display_character}:x={total_width},width={width}"
        )

        advance = width + 1
        advance -= kerning_offset(
            character,
            text[character_index + 1] if character_index + 1 < len(text) else "",
            kerning_rules,
        )
        total_width += advance

    framebuffer = [[False] * max(total_width, 1) for _ in range(8)]
    current_x = 0

    for character_index, character in enumerate(text):
        if character == "\u007F":
            columns = font["\u007F"]
        elif character in font:
            columns = font[character]
        else:
            columns = font.get(" ", (0, 0, 0, 0, 0))

        width = glyph_width(character, columns)
        for glyph_column in range(width):
            pixels = columns[glyph_column]
            x = current_x + glyph_column
            for y in range(8):
                if pixels & (1 << y):
                    framebuffer[y][x] = True

        advance = width + 1
        advance -= kerning_offset(
            character,
            text[character_index + 1] if character_index + 1 < len(text) else "",
            kerning_rules,
        )
        current_x += advance

    return framebuffer, character_layout


def print_framebuffer(framebuffer: list[list[bool]], text: str) -> None:
    print(f"Text: {text!r}")
    width = len(framebuffer[0])
    print("  " + "".join(str(index % 10) for index in range(width)))
    for y in range(8):
        print(f"{y}: " + "".join("#" if framebuffer[y][x] else "." for x in range(width)))


def main() -> None:
    parser = argparse.ArgumentParser(description="Preview text on an 8x8 TM1640 matrix")
    parser.add_argument("text")
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument(
        "--frame",
        action="store_true",
        help="show only the current 8x8 hardware viewport",
    )
    parser.add_argument(
        "--offset",
        type=int,
        default=0,
        help="horizontal column offset for --frame",
    )
    args = parser.parse_args()

    font = parse_font(args.source)
    source = args.source.read_text(encoding="utf-8")
    kerning_rules = parse_kerning_rules(source)
    framebuffer, character_layout = render_full_text(args.text, font, kerning_rules)

    if args.frame:
        offset = max(0, args.offset)
        framebuffer = [
            row[offset:offset + 8] + [False] * max(0, 8 - len(row[offset:offset + 8]))
            for row in framebuffer
        ]

    print_framebuffer(framebuffer, args.text)
    print("Layout:")
    print("  " + "  ".join(character_layout))


if __name__ == "__main__":
    main()
