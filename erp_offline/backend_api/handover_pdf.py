"""Render the original BBGH workbook as a paginated PDF when LibreOffice is absent."""
from io import BytesIO
import os
from pathlib import Path

from openpyxl import load_workbook
from PIL import Image, ImageDraw, ImageFont


def handover_pdf(workbook):
    sheet = load_workbook(BytesIO(workbook), data_only=True).active
    width, height, margin = 1240, 1754, 75
    col_edges = [margin]
    weights = [sheet.column_dimensions[letter].width for letter in "ABCDEFG"]
    for weight in weights:
        col_edges.append(col_edges[-1] + round((width - 2 * margin) * weight / sum(weights)))

    font_dir = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    fonts = {}

    def font_for(cell):
        size = round((cell.font.sz or 11) * 2)
        bold, italic = bool(cell.font.bold), bool(cell.font.italic)
        key = (size, bold, italic)
        if key not in fonts:
            name = {(False, False): "segoeui.ttf", (True, False): "segoeuib.ttf",
                    (False, True): "segoeuii.ttf", (True, True): "segoeuiz.ttf"}[bold, italic]
            fonts[key] = ImageFont.truetype(str(font_dir / name), size)
        return fonts[key]

    def wrap(text, font, available, draw):
        fitted = []
        for paragraph in text.split("\n"):
            line = ""
            for word in paragraph.split():
                candidate = f"{line} {word}" if line else word
                if draw.textlength(candidate, font=font) <= available:
                    line = candidate
                    continue
                if line:
                    fitted.append(line)
                line = ""
                for char in word:
                    if line and draw.textlength(line + char, font=font) > available:
                        fitted.append(line)
                        line = ""
                    line += char
            fitted.append(line)
        return fitted

    ranges = {}
    covered = set()
    for merged in sheet.merged_cells.ranges:
        ranges[merged.min_row, merged.min_col] = merged.max_col
        covered.update((r, c) for r in range(merged.min_row, merged.max_row + 1)
                       for c in range(merged.min_col, merged.max_col + 1)
                       if (r, c) != (merged.min_row, merged.min_col))

    pages = []
    page = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(page)
    y = margin
    for row in sheet.iter_rows(max_col=7):
        if row[0].value == "ĐẠI DIỆN BÊN GIAO" and height - margin - y < 110:
            pages.append(page)
            page = Image.new("RGB", (width, height), "white")
            draw = ImageDraw.Draw(page)
            y = margin
        cells = []
        row_height = 18
        for c in row:
            if (c.row, c.column) in covered:
                continue
            left = col_edges[c.column - 1]
            right = col_edges[ranges.get((c.row, c.column), c.column)]
            font = font_for(c)
            text = "" if c.value is None else str(c.value)
            lines = wrap(text, font, right - left - 14, draw)
            line_height = font.size + 7
            if text:
                row_height = max(row_height, len(lines) * line_height + 12)
            cells.append((c, left, right, font, lines, line_height))
        # Split very tall wrapped cells at line boundaries so text stays inside the page.
        consumed = 0
        while consumed < row_height:
            available = height - margin - y
            remaining = row_height - consumed
            if available < remaining and (remaining <= height - 2 * margin or available < 48):
                pages.append(page)
                page = Image.new("RGB", (width, height), "white")
                draw = ImageDraw.Draw(page)
                y = margin
                available = height - 2 * margin
            length = min(remaining, available)
            for cell, left, right, font, lines, step in cells:
                if cell.fill.patternType == "solid":
                    draw.rectangle((left, y, right, y + length), fill="#EEEEEE")
                if cell.border.bottom and cell.border.bottom.style:
                    draw.rectangle((left, y, right, y + length), outline="#888888")
                for line_index, line in enumerate(lines):
                    start = 6 + line_index * step
                    if not consumed <= start < consumed + length:
                        continue
                    px = left + 7
                    if cell.alignment.horizontal == "center":
                        px = left + (right - left - draw.textlength(line, font=font)) / 2
                    draw.text((px, y + start - consumed), line, font=font, fill="black")
            y += length
            consumed += length
    pages.append(page)
    output = BytesIO()
    pages[0].save(output, format="PDF", save_all=True, append_images=pages[1:], resolution=150)
    return output.getvalue()
