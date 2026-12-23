# Manuscript and supporting information

The source includes the finished figures. Extract the entire archive before building. The following commands use PowerShell, latexmk, pdfLaTeX and BibTeX. Run them from the extracted directory.

~~~powershell
./scripts/build-main.ps1
./si/scripts/build-supplement.ps1
python ./scripts/assemble.py main.pdf si/2D_Supplemental/SI_failure_modes.pdf beta_main.pdf
~~~

The assembly step uses Python 3 with pypdf and reportlab and reads the installed Windows Times New Roman font. It links the 33-page article and the 39-page supplement. The note on article page 33 explains the empirical fits and synthetic illustrations in this review edition.
