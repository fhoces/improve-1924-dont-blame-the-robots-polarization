# Improvement of "Don't Blame the Robots: Assessing the Job Polarization Explanation of Growing Wage Inequality" (Mishel, Shierholz and Schmitt)

Economic Policy Institute and Center for Economic and Policy Research working paper, 19 November 2013.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
by the census project, that rebuilds Figure E (change in log employment shares by occupational wage percentile, 1979-89, 1989-2000 and
2000-07) from public CPS files, and compares it with the published chart under a rule fixed before any result. Everything is in `improved/`.
It holds none of the authors' materials and no input data.

## Where to get the original materials

- **The paper**: https://www.epi.org/publication/technology-inequality-dont-blame-the-robots/. The authors published no code and no data for it.
  Section 2 of the report lists the places searched.
- **CPS Merged Outgoing Rotation Group extracts** (NBER, public, no sign-in): https://data.nber.org/morg/annual/, files morg79.dta, morg80.dta,
  morg82.dta, morg83.dta, morg85.dta, morg89.dta, morg00.dta, morg02.dta, morg03.dta, morg05.dta and morg07.dta (about 500 MB). Put them in
  `improved/inputs/nber/`.
- **Occupation crosswalk programs and tables** (David Autor's data archive at MIT, entry of Acemoglu and Autor 2011, "Additional May/ORG Prep
  Files", public): morg-prep.zip, at https://www.dropbox.com/s/6clkhphmyw4a0w4/morg-prep.zip when this was done. Put the zip, unopened, in
  `improved/inputs/autor/`. The paper names a zip of another name (morg-wage-prep.zip) at an old address that no longer answers.
- **The chart image of Figure E** (read for the comparison): https://files.epi.org/charts/img/2132.png. Put it in `improved/inputs/figs/` as
  `figE_2132.png`.
- **Read for reference, not needed to run**: Autor's programs of the figure the paper replicates (same archive, fig-10.zip,
  https://www.dropbox.com/s/g45cbi3s6oi788p/fig-10.zip), for the percentile construction and the bandwidth; and David Dorn's crosswalk files
  (https://www.ddorn.net/data.htm). The do-files inside morg-prep.zip are read by the code from the zip; nothing of them is copied here.
- `improved/inputs/SOURCES.tsv` lists each file with its address, date and checksum.

## Running

Python 3.11 with numpy, pandas, Pillow, matplotlib and statsmodels. From `improved/`, with the inputs in place:

    python3 -I code/run_all.py inputs out      # the three curves and the fit statistics
    python3 -I test/run_tests.py inputs        # step tests, each with a planted error
    python3 -I test/compare.py out             # comparison with the targets, written to out/checks.txt

Section 8 of the report has the other commands.
