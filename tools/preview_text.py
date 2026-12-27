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
    font["\u007F"] = parse_degree(text)
    return font


def glyph_width(character: str, columns: tuple[int, int, int, int, int]) -> int:
    if character == "\u007F":
        return 4
    if character == " ":
        return 2

    for column in range(4, -1, -1):
        if columns[column] != 0:
            return column + 1
    return 0


def kerning_offset(left: str, right: str) -> int:
    if right == "T" and left.islower():
        return 1 if left in "dfl" else 2
    if left in "FJLPT" and right.islower():
        if left == "T":
            tall_letters = "bhk"#"bdfhklt"
            return 1 if right in tall_letters else 2
        return 1
    if right in "lj" and (left.isalnum()):
        return 1
    if left == "f" and right.isalnum():
        return 1
    if left == "r" and right.lower() in "aeiou":
        return 1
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
    }
    return "".join(replacements.get(character, character) for character in text)


def parse_degree(source: str) -> tuple[int, int, int, int, int]:
    match = re.search(
        r"static\s+const\s+uint8_t\s+TM1640_DEGREE_GLYPH\[5\]\s*="
        r"\s*\{([^{}]+)\}",
        source,
    )
    if not match:
        return (0x06, 0x09, 0x09, 0x06, 0x00)
    values = [
        int(value, 16)
        for value in re.findall(r"0x([0-9A-Fa-f]{2})", match.group(1))
    ]
    return tuple(values) if len(values) == 5 else (0x06, 0x09, 0x09, 0x06, 0x00)


def render_full_text(
    text: str,
    font: dict[str, tuple[int, int, int, int, int]],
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
        character_layout.append(
            f"{character}:x={total_width},width={width}"
        )

        advance = width + 1
        advance -= kerning_offset(
            character,
            text[character_index + 1] if character_index + 1 < len(text) else "",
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
    framebuffer, character_layout = render_full_text(args.text, font)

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
