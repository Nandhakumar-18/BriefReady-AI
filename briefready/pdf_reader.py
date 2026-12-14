"""Single-purpose PDFium subprocess. Only plain text crosses back to Flask."""

import sys


def main():
    if sys.platform.startswith("linux"):
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (384 * 1024**2, 384 * 1024**2))
        resource.setrlimit(resource.RLIMIT_CPU, (7, 8))

    import pypdfium2 as pdfium
    with pdfium.PdfDocument(sys.stdin.buffer.read()) as document:
        if not 1 <= len(document) <= 20:
            return 1
        lines = []
        for page in document:
            textpage = page.get_textpage()
            if textpage.count_chars() > 16000:
                return 1
            lines.append(textpage.get_text_bounded())
            textpage.close()
            page.close()
            if sum(map(len, lines)) > 16000:
                return 1
    sys.stdout.buffer.write("\n".join(lines).encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
