#!/usr/bin/env python3
"""The printable calendars as PDFs to download and as small pictures for the pages that list them.

Both are made from the built pages themselves, so they can't disagree with them. Run when the year,
a pattern or the print styles change:
    python3 src/tools/build.py && python3 src/tools/pictures.py && python3 src/tools/build.py
Needs Google Chrome (or Chromium), pdftoppm (poppler) and Pillow.
"""
import functools
import http.server
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path

from PIL import Image

import build
import guides
import holidays
import maker

CHROME = next((c for c in map(shutil.which, ("google-chrome", "chromium", "chromium-browser", "chrome")) if c), None)


# The site has no web fonts, so a phone shows its own; the PDFs carry the app's font (also smaller files).
NUNITO = "".join(f'@font-face{{font-family:"Nunito";font-weight:{w};src:url(/src/tools/fonts/{f})}}'
                 for w, f in (("100 700", "Nunito_700Bold.ttf"), ("800 900", "Nunito_800ExtraBold.ttf")))


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path != "/assets/style.css":
            return super().do_GET()
        css = (NUNITO + (build.OUT / "assets" / "style.css").read_text()).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/css")
        self.send_header("Content-Length", str(len(css)))
        self.end_headers()
        self.wfile.write(css)


def as_picture(pdf, page, out, tmp):
    subprocess.run(["pdftoppm", "-r", "144", "-f", str(page), "-l", str(page), "-png", "-singlefile", str(pdf), f"{tmp}/page"], check=True, stderr=subprocess.DEVNULL)
    Image.open(f"{tmp}/page.png").convert("RGB").resize((600, 776), Image.LANCZOS).quantize(48, dither=Image.Dither.NONE).save(out, optimize=True)


def to_pdf(url, pdf, tmp):
    subprocess.run([CHROME, "--headless", "--no-sandbox", "--disable-gpu", f"--user-data-dir={tmp}/chrome", "--lang=en-US", "--no-pdf-header-footer", "--virtual-time-budget=4000",
                    f"--print-to-pdf={pdf}", url], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)


def main():
    pdfs, pictures = build.ROOT / "assets" / "pdf", build.ROOT / "assets" / "img"
    pdfs.mkdir(parents=True, exist_ok=True)
    pictures.mkdir(parents=True, exist_ok=True)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(build.OUT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory() as tmp:
        for key in list(guides.PATTERNS) + ["blank"]:
            pdf = pdfs / build.pdf_name(key)
            to_pdf(f"http://127.0.0.1:{server.server_port}{build.PRINT_PATH}{key}/", pdf, tmp)
            if shutil.which("qpdf"):  # half the size, nothing lost
                subprocess.run(["qpdf", "--replace-input", "--object-streams=generate", "--recompress-flate", "--compression-level=9", str(pdf)], check=True)
            pages = subprocess.run(["pdfinfo", str(pdf)], check=True, capture_output=True, text=True).stdout
            n = next(line.split()[-1] for line in pages.splitlines() if line.startswith("Pages:"))
            as_picture(pdf, 1, pictures / build.picture_name(key), tmp)
            print(f"{pdf.name}: {n} page(s), {pdf.stat().st_size // 1024} KB; picture {(pictures / build.picture_name(key)).stat().st_size // 1024} KB")
        pdf = pdfs / f"{build.PLANNER_FILE}.pdf"
        to_pdf(f"http://127.0.0.1:{server.server_port}{holidays.PLANNER_PATH}", pdf, tmp)
        if shutil.which("qpdf"):
            subprocess.run(["qpdf", "--replace-input", "--object-streams=generate", "--recompress-flate", "--compression-level=9", str(pdf)], check=True)
        as_picture(pdf, 1, pictures / f"{build.PLANNER_FILE}.png", tmp)
        print(f"{pdf.name}: {pdf.stat().st_size // 1024} KB")
        # The maker's own card: its November page, with two made-up names.
        link = f"#s=2-2-3&d={guides.CAL_START}&a=Alex&b=Sam&m={guides.CAL_YEAR}-01&w=sun&c=US&v=months"
        to_pdf(f"http://127.0.0.1:{server.server_port}{maker.PATH}{link}", f"{tmp}/maker.pdf", tmp)
        as_picture(f"{tmp}/maker.pdf", 11, pictures / build.MAKER_PICTURE, tmp)
        print(f"{build.MAKER_PICTURE}: {(pictures / build.MAKER_PICTURE).stat().st_size // 1024} KB")
    server.shutdown()


if __name__ == "__main__":
    main()
