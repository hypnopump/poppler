"""Run with python3 test/inline-image-text.py /path/to/pdftotext."""
import base64
import subprocess
import sys
import zlib


def make_pdf(image):
    draw = b"BT /F1 12 Tf 10 80 Td (before) Tj ET\n"
    draw += b"BI " + image + b"\nEI\n"
    draw += b"BT /F1 12 Tf 10 40 Td (after) Tj ET\n"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 100 100] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length %d >>\nstream\n" % len(draw) + draw + b"endstream",
    ]
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = []
    for index, obj in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf += b"%d 0 obj\n" % index + obj + b"\nendobj\n"
    start = len(pdf)
    pdf += b"xref\n0 6\n0000000000 65535 f \n"
    for offset in offsets:
        pdf += b"%010d 00000 n \n" % offset
    pdf += b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % start
    return pdf


def check(binary):
    # Exercise both sides of the 4096-byte discard buffer boundary.
    for size in (4095, 4096, 4097, 8193):
        for mask in (True, False):
            width = size * 8 - 1 if mask else size
            header = b"/W %d /H 1 " % width
            header += b"/IM true /BPC 1 " if mask else b"/CS /G /BPC 8 "
            data = b" EI " + bytes(size - 4)
            for filters, stream in [
                (b"", data),
                (b"/F /Fl ", zlib.compress(data)),
                (b"/F [/A85 /Fl] ", base64.a85encode(zlib.compress(data)) + b"~>"),
            ]:
                pdf = make_pdf(header + filters + b"ID\n" + stream)
                text = subprocess.check_output([binary, "-", "-"], input=pdf)
                assert text.split() == [b"before", b"after"], (width, mask, filters, text)


if __name__ == "__main__":
    check(sys.argv[1])
