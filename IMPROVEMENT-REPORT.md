# Improvement report: Don't Blame the Robots, Figure E

| | |
|---|---|
| Study | Don't Blame the Robots: Assessing the Job Polarization Explanation of Growing Wage Inequality |
| Authors | Lawrence Mishel, Heidi Shierholz and John Schmitt, 2013 |
| Version used | EPI-CEPR working paper, 19 November 2013, https://www.epi.org/publication/technology-inequality-dont-blame-the-robots/ |
| Census score before | 2 of 6: method described in detail with no materials |
| Census score after | 4 of 6: the chain runs from public raw data and the main output misses; marks "our code, written from the paper; public CPS files; main output misses" |
| Date | 28 December 2026 |
| Done by | Claude Opus 5.5, under the census project's improvement protocol |
| Cost | 11.56 dollars at API list prices: 7.36 for the searches, the code and its checks and 4.20 for the second check and this repository |

## 1. Summary
The authors published no code and no data for Figure E, the job polarization plot that the paper's summary leans on. This improvement adds code that builds Figure E from the public CPS outgoing rotation group files, with the occupation crosswalk programs the paper cites, and compares it with the published chart under a rule fixed before any result. The three curves have the shape of the published ones, and the 1979-89 fit statistics match the printed ones, but only 17 of 22 points read off the chart fall within the band, so Figure E misses and the score is 4.

## 2. What the authors published
The authors published the paper as a web page and a PDF, with chart images. They published no code and no data. The chart page offers images only. The appendix on wage data that the paper points to (Appendix B of Mishel et al. 2012) is no longer at its address. The co-publisher's page answers "page not found". The paper names two zip files of David Autor's programs at an old MIT address; both answer "not found".
Searched again on 28 December 2026: GitHub repositories by title (nothing by the authors), the DataCite registry for the study (no candidate). The census project's earlier search (12 and 18 December 2026) covered Zenodo, Harvard Dataverse, the EPI and CEPR pages and the authors' pages, with no package found.
David Autor's current data archive (MIT) holds the programs the paper cites, under the entry of Acemoglu and Autor (2011): "Additional May/ORG Prep Files" (the occupation crosswalks for the CPS) and the programs of the Figure 10 that the authors replicate. These are Autor's files, not the authors'.

## 3. What was improved
Code (folder `code/`). One command builds the three curves of Figure E for 1979-89, 1989-2000 and 2000-07 from eleven annual CPS outgoing rotation group files. The steps follow the paper: workers aged 18 to 64 with a valid wage and usual hours, unincorporated self-employed left out, weights equal to the survey weight times usual weekly hours; occupations made consistent across the coding changes of 1983, 1992 and 2003 with the crosswalk programs the paper cites; occupations ranked by their 1979 mean wage and spread over 100 percentiles of 1979 employment; the change in the log employment share of each percentile; the 1982-83 and 2002-03 changes replaced by the average of the four neighbouring annual changes, as the notes of Figure F say; a locally weighted smoothing with bandwidth 0.8. It also computes the fit statistics the paper prints (the lowess R-squared of footnote 24 and the quadratic fit of footnote 25).

The crosswalk tables and their adjustment lines are read at run time from the published program files; none is typed into the code. Every choice the paper leaves open is a named switch in `code/settings.json`.

A reading of the published chart (`code/digitize_figE.py`): the three curves are read at 24 points from the chart image, with the axes calibrated from the image's own tick marks. 22 points away from zero are the targets.

## 4. How it was checked
Before any result, the census project fixed the targets, the match rule and every choice in a dated note. Rule: a point matches when it lies within 4 percent of the value read plus 0.003 for the reading, with the same sign; Figure E matches when all 22 points match.

Result: 17 of 22 points match. Figure E misses. All 8 points of 1979-89 match. The misses are three points of 1989-2000 (the 10th, 40th and 45th percentiles) and two of 2000-07 (the 15th and 20th). The curves have the same shape as the published ones: in 1979-89 and 1989-2000 the bottom loses less than the middle and the top gains most; in 2000-07 only the bottom few percentiles grow and the upper half is flat. The largest gap is at the bottom of the 1989-2000 curve (-0.105 against -0.080 at the 10th percentile).

The first run counted 9 of 22. A second check by a new agent found that the share of each percentile had been computed over all employment, while the paper's data appendix and the program it follows keep only occupations ranked in 1979. That moved each period's curve by one constant (about 0.008 for 1979-89). With the share among ranked occupations, 17 of 22 points match. The fit statistics below do not change. The result is sensitive to small sample choices: leaving out the 0.3 percent of 1979 workers who have no code in the main class-of-worker variable (they are private or government workers by the recode) gives 20 of 22.

Printed numbers on the same lines: lowess R-squared 1979-89 0.210 against 0.213 (match); 1989-2000 0.210 against 0.174 (miss); 2000-07 0.041 against 0.039 (miss: within 4 percent but does not round to 0.039); without the coding-break adjustment 0.045 against 0.043 and 0.052 against 0.043 (miss). Quadratic fit, 1979-89: R-squared 0.228 against 0.232, t statistics -2.54 and 3.63 against -2.58 and 3.68 (all match). 1989-2000 and 2000-07 quadratic fits miss. In all, 4 of 15 printed numbers match.

After the miss, each open choice was changed alone, once, as a diagnostic (not a result; `test/diagnostics.py`). None gives a match. None does better than the default.

Step tests, each with a planted error that must fail (`test/run_tests.py`): the smoothing window, the percentile bins (planted: occupations sorted by code), the shares adding to one (planted: no division by the year's total), the coding-break adjustment (planted: wrong years), and the crosswalk (planted: the 1983-1991 table on 1979 codes). All pass and all planted errors are caught. The run also stops when more than 1 percent of a year's workers get no consistent occupation code, so that a wrong merge key cannot drop rows in silence. The second check planted two more errors: percentile weights not divided by each occupation's width (caught by two step tests) and codes of 2003 on not divided by 10 (caught by that stop). A rerun from a clean copy gave the same files.

## 5. What it does not do
It does not reproduce the authors' own numbers: at the 22 counted points the curves differ from the chart by up to 0.026. It does not use the authors' wage construction (Appendix B of Mishel et al. 2012, which could not be read), so top codes, trimming and workers whose hours vary may be treated differently. The occupation crosswalk programs come from David Autor's current archive; the paper cites a zip file of another name at an old address, and whether the two hold the same programs is not known. It rebuilds only Figure E and the fit statistics of Figure F and footnote 25, not the paper's other tables. Figures A and B of the paper show other authors' data.

## 6. Choices the paper does not state
All are switches in `code/settings.json`, listed with their place in the paper in `out/choices.tsv`.
- Hourly wage: hourly paid workers' reported rate, others weekly earnings over usual hours; top-coded weekly earnings times 1.4; no trimming. It only affects the 1979 ranking.
- Person weight: the outgoing rotation group earnings weight, times usual weekly hours.
- Workers whose hours vary (from 1994) have no hours and so no weight.
- Ranking: hours-weighted mean log hourly wage in 1979 (the Figure E note says mean wage; the switch gives the mean of wage levels).
- Percentiles: occupations split across 100 bins of 1979 employment, as in Autor's published program for the figure the paper replicates.
- Share of each year's employment in the occupations ranked in 1979, as the data appendix and the program the paper follows do (the switch: share of all employment).
- Coding-break adjustment on the log shares of percentiles, by the mean of four annual changes (Figure F notes). Footnote 19 can be read as the mean of two two-year changes; that reading is a switch.
- Smoothing: the lowess method of Stata (symmetric window, no robustness passes), bandwidth 0.8, the bandwidth of the figure the paper replicates.
- Class of worker codes in files without labels, from the CPS codebooks. Workers with a valid wage but no code in the main class-of-worker variable are kept.

## 7. How to get the data
- CPS outgoing rotation group extracts, NBER: https://data.nber.org/morg/annual/ (files morg79.dta, morg80.dta, morg82.dta, morg83.dta, morg85.dta, morg89.dta, morg00.dta, morg02.dta, morg03.dta, morg05.dta, morg07.dta). Public, no sign-in. About 500 MB in all.
- Occupation crosswalk programs and tables: David Autor's data archive at MIT (economics.mit.edu, data archive, entry "Skills, Tasks and Technologies: Implications for Employment and Earnings", link "Additional May/ORG Prep Files", morg-prep.zip). Public, no sign-in.
- The chart image of Figure E, read for the comparison: https://files.epi.org/charts/img/2132.png
The repository holds no data. `inputs/SOURCES.tsv` lists each file with its address, date and checksum.

## 8. How to run it
Python 3.11 with numpy, pandas, Pillow, matplotlib and statsmodels. From the folder `improved/`, with the files of section 7 in `inputs/nber/`, `inputs/autor/` and `inputs/figs/`:
`python3 -I code/run_all.py inputs out` (the three curves and the fit statistics, about two minutes)
`python3 -I test/run_tests.py inputs` (the step tests)
`python3 -I test/compare.py out` (the comparison with the targets, written to `out/checks.txt`)
`python3 -I code/plot_figE.py out` (the plot of our curves)
`python3 -I test/diagnostics.py inputs out/diagnostics` (each switch changed alone; not a result)
The figure reading: `python3 -I code/digitize_figE.py inputs/figs/figE_2132.png log/figE_read.tsv`.

## 9. Files
All in `improved/`.
- `code/`: `run_all.py` (the chain), `occ_crosswalk.py` (reads the cited crosswalk programs), `fits.py` (smoothing and fit statistics), `settings.json` (the switches), `digitize_figE.py` (reading the published chart), `plot_figE.py`.
- `test/`: `run_tests.py` (step tests with planted errors), `targets.tsv` (points read and printed numbers), `compare.py`, `diagnostics.py`.
- `out/`: `figE_curves.tsv`, `fit_stats.tsv`, `checks.txt`, `tests.txt`, `choices.tsv`, `samples.tsv`, `rank_1979.tsv` (our 1979 occupation ranking from the CPS), `crosswalk_counts.tsv`, `figE_ours.png`, `diagnostics/summary.tsv`.
- `log/frozen.txt`: the note fixed before any result, with the lines added at the second check; `log/figE_read.tsv`: the chart reading.
- `inputs/SOURCES.tsv`: each input with its address, date and checksum. No data in the repository.

## Note of 29 December 2026: the 10 percent match rule

On 29 December 2026 the project lead changed the census project's match rule: a re-run number matches when it is within 10 percent of the printed number and in the same direction. The condition that it also round to the printed digits was dropped, and a printed bound is compared as the printed number. The rules for a match stated in this file are those in force when it was written (within 4 percent, and in some cases rounding to the printed digits). Under the new rule the level of this study, 4 of 6, does not change.
