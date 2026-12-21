"""Engine pembuatan dokumen PDF berkop.

Dipakai oleh generate.py di tiap folder data/<nama-dokumen>/:

    from engine import build_pdf, load_config, merge_pdfs, make_styles, ...
"""
from .cli import parse_args
from .document import (
    BULAN,
    build_pdf,
    ensure_unique,
    format_tanggal,
    make_styles,
    merge_pdfs,
    signature_block,
    slug,
)
from .kop import (
    MARGIN_B,
    MARGIN_L,
    MARGIN_R,
    MARGIN_T,
    PAGE_H,
    PAGE_W,
    draw_kop,
    load_config,
)

__all__ = [
    "BULAN", "MARGIN_B", "MARGIN_L", "MARGIN_R", "MARGIN_T", "PAGE_H", "PAGE_W",
    "build_pdf", "draw_kop", "ensure_unique", "format_tanggal", "load_config",
    "make_styles", "merge_pdfs", "parse_args", "signature_block", "slug",
]
