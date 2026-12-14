"""Draw the current plain-text brief without interpreting HTML or external assets."""

from io import BytesIO
from pathlib import Path
import re
from threading import Lock

import reportlab
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

WIDTH, HEIGHT = A4
NAVY, TEAL, INK, SLATE = "#112540", "#007C72", "#273D56", "#51657C"
LOCK = Lock()
COLORS = {"Confirmed": TEAL, "Unclear": "#975400", "Missing": "#B43B51"}
SECTION = re.compile(r"(.{1,40})  \[(Confirmed|Unclear|Missing)\]")


def register_fonts():
    if "Brief" in pdfmetrics.getRegisteredFontNames():
        return
    families = [
        (Path("C:/Windows/Fonts"), "arial.ttf", "arialbd.ttf"),
        (Path("/usr/share/fonts/truetype/dejavu"), "DejaVuSans.ttf", "DejaVuSans-Bold.ttf"),
        (Path(reportlab.__file__).parent / "fonts", "Vera.ttf", "VeraBd.ttf"),
    ]
    for folder, regular, bold in families:
        if (folder / regular).is_file() and (folder / bold).is_file():
            pdfmetrics.registerFont(TTFont("Brief", str(folder / regular)))
            pdfmetrics.registerFont(TTFont("BriefBold", str(folder / bold)))
            return
    raise ValueError("No PDF fonts available. Download TXT instead.")


def wrap(text, width, size):
    # Linear scan also handles long URLs and text without spaces.
    lengths = pdfmetrics.getFont("Brief").face.charWidths
    start = last = 0
    used = 0
    for i, ch in enumerate(text):
        used += lengths.get(ord(ch), 1000) * size / 1000
        if used > width:
            end = last if last > start else i
            yield text[start:end].rstrip()
            start = end
            used = pdfmetrics.stringWidth(text[end:i + 1], "Brief", size)
        if ch.isspace():
            last = i + 1
    yield text[start:]


class Page:
    def __init__(self, canvas, data):
        self.canvas = canvas
        self.mode = "Gemini" if data.mode == "gemini" else "Local rules"
        self.edited = data.edited
        self.number = 0
        self.new_page()

    def text(self, x, y, value, size=10, color=INK, bold=False, right=False):
        c = self.canvas
        c.setFillColor(color)
        c.setFont("BriefBold" if bold else "Brief", size)
        (c.drawRightString if right else c.drawString)(x, y, value)

    def new_page(self):
        c = self.canvas
        if self.number:
            c.showPage()
        self.number += 1
        c.setFillColor(NAVY)
        c.rect(0, HEIGHT - 104, WIDTH, 104, fill=1, stroke=0)
        c.setFillColor("#45D5BC")
        c.rect(0, HEIGHT - 107, WIDTH, 3, fill=1, stroke=0)
        self.text(44, HEIGHT - 35, "BRIEFREADY AI", 10, "#6DEBD5", True)
        self.text(43, HEIGHT - 78, "Project brief", 27, "#FFFFFF", True)
        self.text(WIDTH - 44, HEIGHT - 36, self.mode, 10, "#FFFFFF", True, True)
        note = "Edited draft | Unverified changes" if self.edited else "For client review"
        self.text(WIDTH - 44, HEIGHT - 76, note, 10, "#DBE8F4", right=True)
        c.setStrokeColor("#D6E4EB")
        c.line(44, 49, WIDTH - 44, 49)
        self.text(44, 30, "BriefReady AI   /   Project brief", 9, SLATE)
        self.text(WIDTH - 44, 30, f"Page {self.number}", 9, SLATE, right=True)
        self.y = HEIGHT - 139

    def space(self, height):
        if self.y - height < 54:
            self.new_page()

    def line(self, line):
        section = SECTION.fullmatch(line)
        if section or line in ("OPEN QUESTIONS", "APPROVED PRIORITIES"):
            self.space(44)
            self.y -= 5
            title = section[1] if section else line.capitalize()
            self.text(44, self.y, title, 13, NAVY, True)
            if section:
                self.text(WIDTH - 44, self.y, section[2], 10, COLORS[section[2]], True, True)
            self.y -= 20
        elif not line.strip():
            self.y -= 9
        else:
            bullet = line.startswith("- ")
            for i, chunk in enumerate(wrap(line[2:] if bullet else line, WIDTH - 104, 10.5)):
                self.space(16)
                if bullet and i == 0:
                    self.canvas.setFillColor(TEAL)
                    self.canvas.circle(49, self.y + 3, 2.1, fill=1, stroke=0)
                self.text(59 if bullet else 44, self.y, chunk, 10.5)
                self.y -= 16


def render_pdf(data):
    text = data.text.strip().replace("\t", "    ")
    if not text or len(text.splitlines()) > 1500:
        raise ValueError("Use a nonempty brief of up to 1,500 lines.")
    # ReportLab's font registry and subsets are shared across threads.
    with LOCK:
        register_fonts()
        supported = pdfmetrics.getFont("Brief").face.charToGlyph
        if any(ord(ch) not in supported and ch not in "\r\n" for ch in text):
            raise ValueError("The server font cannot display some characters. Use TXT to preserve them.")
        buffer = BytesIO()
        canvas = Canvas(buffer, pagesize=A4, pageCompression=1)
        canvas.setTitle("Project brief")
        canvas.setAuthor("BriefReady AI")
        page = Page(canvas, data)
        for index, line in enumerate(text.splitlines()):
            if index or line != "PROJECT BRIEF":
                page.line(line)
        canvas.save()
        return buffer.getvalue()
