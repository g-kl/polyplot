"""SVG to PDF/PNG conversion, optional PDF version downgrade, and copies to hand-off paths."""
import shutil
import subprocess
from pathlib import Path

from .compose import native_size, parse


def svg_to_png(svg_path, png_path, dpi: int = 300, background: str | None = None):
    import cairosvg
    w_in, _ = native_size(parse(svg_path))
    cairosvg.svg2png(url=str(svg_path), write_to=str(png_path),
                     output_width=int(round(w_in * dpi)), background_color=background)
    return Path(png_path)


def svg_to_pdf(svg_path, pdf_path):
    import cairosvg
    cairosvg.svg2pdf(url=str(svg_path), write_to=str(pdf_path))
    return Path(pdf_path)


def downgrade_pdf(pdf_path, version: str) -> bool:
    """Rewrite a pdf at an older version with ghostscript; False when gs is unavailable."""
    gs = shutil.which("gs")
    if gs is None:
        return False
    pdf_path = Path(pdf_path)
    tmp = pdf_path.with_suffix(".gs.pdf")
    subprocess.run([gs, "-q", "-dNOPAUSE", "-dBATCH", "-dSAFER", "-sDEVICE=pdfwrite",
                    f"-dCompatibilityLevel={version}", f"-sOutputFile={tmp}", str(pdf_path)],
                   check=True)
    tmp.replace(pdf_path)
    return True


def export(svg_path, formats=("svg", "pdf", "png"), *, dpi=300, pdf_version=None, copy_to=()):
    """Write the requested siblings of ``svg_path`` (kept on disk); returns (written paths, warnings)."""
    svg_path = Path(svg_path)
    written, warns = [], []
    if "svg" in formats:
        written.append(svg_path)
    if "pdf" in formats:
        pdf = svg_to_pdf(svg_path, svg_path.with_suffix(".pdf"))
        if pdf_version and not downgrade_pdf(pdf, pdf_version):
            warns.append(f"ghostscript not found; {pdf.name} left at cairo's pdf version")
        written.append(pdf)
    if "png" in formats:
        written.append(svg_to_png(svg_path, svg_path.with_suffix(".png"), dpi))
    for dest in ([copy_to] if isinstance(copy_to, (str, Path)) else copy_to):
        dest = Path(dest)
        if dest.suffix:
            src = next((p for p in written if p.suffix == dest.suffix), None)
            if src is None:
                warns.append(f"copy_to {dest}: no {dest.suffix} output to copy")
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
        else:
            dest.mkdir(parents=True, exist_ok=True)
            for p in written:
                shutil.copy2(p, dest / p.name)
    return written, warns
