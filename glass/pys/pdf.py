"""
PDF helpers (merge, remove protection).
"""

from __future__ import annotations

def merge_pdf(inputPdf: list[str], outPdf: str) -> str:
    """
    Merge several PDF files into one, in the given order. Requires ``PyPDF2``.

    Parameters
    ----------
    inputPdf : list of str
        Paths to the PDF files to merge.
    outPdf : str
        Path to the output PDF.

    Returns
    -------
    str
        ``outPdf``.
    """
    
    from PyPDF2 import PdfFileWriter, PdfFileReader
    
    pdf_writer = PdfFileWriter()
    
    for _pdf in inputPdf:
        pdf_reader = PdfFileReader(_pdf)
        for page in range(pdf_reader.getNumPages()):
            pdf_writer.addPage(pdf_reader.getPage(page))
    
    with open(outPdf, 'wb') as fh:
        pdf_writer.write(fh)
    
    return outPdf


def unsecure(pdfs: str | list[str], out_res: str) -> str:
    """
    Remove password protection from PDF files with ``qpdf --decrypt``.

    ``qpdf`` must be installed and on the PATH.

    Parameters
    ----------
    pdfs : str or list of str
        A folder (all ``.pdf`` files in it are processed), a PDF path or a list
        of PDF paths.
    out_res : str
        Output folder; files keep their original names.

    Returns
    -------
    str
        ``out_res``.
    """

    import os
    from glass.pys  import execmd

    if os.path.isdir(pdfs):
        from glass.pys .oss import lst_ff

        pdfs = lst_ff(pdfs, file_format='.pdf')
    
    else:
        from glass.pys  import obj_to_lst

        pdfs = obj_to_lst(pdfs)
    
    for pdf in pdfs:
        of = os.path.join(
            out_res, os.path.basename(pdf)
        )
        execmd(f"qpdf --decrypt {pdf} {of}")
    
    return out_res
