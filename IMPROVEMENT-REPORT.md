# Improvement report: The Rise of Robots in China

| | |
|---|---|
| Study | The Rise of Robots in China |
| Authors | Hong Cheng, Ruixue Jia, Dandan Li and Hongbin Li, 2019 |
| Version used | Journal of Economic Perspectives 33(2), 71-88, with its online appendix, https://doi.org/10.1257/jep.33.2.71 |
| Census score before | 3 of 7: method described in detail; no code or data published: the replication package holds only a statement that the authors hope to publish their survey data later, and a license |
| Census score after | 4 of 7: code of ours for the firm-survey result of Figure 3A, written from the paper and tested on made-up firm files; the survey data are restricted; mark "our code, never run on the authors' data" |
| Date | 29 December 2026 |
| Done by | Claude Opus 5.5, under the census project's improvement protocol |
| Cost | 3.79 dollars at API list prices: 1.86 for the searches, the code and its checks and 1.93 for the second check and this repository |

## 1. Summary
The authors published no code and no data, and their headline (87,000 industrial robots sold in China in 2016, about 30 percent of the world market, Table 1) is a count of the International Federation of Robotics (IFR) divided by another printed count. This improvement adds code, written from the paper, for the result the authors computed from their own firm survey: the share of firms using robots in 2015 and the Figure 3A estimate (one standard deviation more log workers goes with 8.3 percentage points more robot adoption, after province and industry fixed effects). The code was tested on made-up firm files only, because the survey data need an approved application; the new score means that anyone with access to the data can run the authors' described steps in one command.

## 2. What the authors published
- The replication package at openICPSR (project 114032, version 1) holds a statement that the authors hope to make the survey data public after their papers are published, and a license. No code, no data.
- The online appendix gives summary statistics of the survey (Appendix Table 1) and two figures.
- Searched again on 29 December 2026: DataCite by title (only version 1 of the package; no version 2), GitHub (three searches, nothing), the survey's archive page at the Hong Kong University of Science and Technology (data still "Restricted access", behind a Data Use Application and Agreement Form), and Ruixue Jia's publications page (a draft and two summaries, no data or code link for this paper). The openICPSR page refused the script and was not seen again.

## 3. What was improved
- `code/pipeline.py` and `code/run_all.py`: from a firm file of the China Employer-Employee Survey (CEES), 2016 wave, to (a) the unweighted share of firms that answered yes to the question whether they used robots in production in 2015 (p. 80), and (b) the Figure 3A regression: robot use (1 or 0) on the logarithm of the number of workers in 2015, standardized to mean 0 and standard deviation 1, with province and industry fixed effects, ordinary least squares, robust standard errors (p. 81-82, Figure 3 note, Table 2 note). It also writes the dots of the binned scatter plot and a file of every choice with its place in the paper.
- `code/settings.json`: every open choice as a named switch (industry grouping, sample of the standardization, weights, type of robust standard error, column names).
- `inputs/cic2_to_ifr12.tsv`: our own table that puts the Chinese two-digit industry codes into the 12 IFR industries the paper names (p. 81). The authors' table is not printed.
- `test/make_fake.py` and `test/run_tests.py`: made-up firm files shaped like the survey (1,115 firms in two provinces, 40 districts, 26 prefectures, four-digit industry codes, a few blank and one zero worker count, blank assets) and the tests below.

## 4. How it was checked
- The share equals the count of yes answers over all firms (passed).
- The estimate and its robust standard error equal those of an independent regression with full dummies in statsmodels, to eight decimals (passed).
- On 20,000 made-up firms drawn with a known slope of 0.05 per standard deviation, the code finds 0.049 (standard error 0.003) (passed).
- The 1,115-firm made-up file runs end to end; firms without a usable worker count are left out and counted (passed). The slope of the binned plot equals the estimate (passed).
- The printed summary statistics of the robot question (N 1,115, mean 0.086, standard deviation 0.281, Appendix Table 1) fit an unweighted mean: 96 firms of 1,115 give 0.0861 and 0.2806 (passed).
- Four errors were planted in copies of the code, and each made a test fail: no standardization, industry fixed effects left out, blank worker counts read as one worker, the share computed over firms with a worker count only.
- A run from a clean copy gave the same files. These checks were run by the builder.
- A second check by a new helper wrote its own version of the share and the Figure 3A regression from the paper alone (numpy, dummies and robust errors by hand) before reading this code. On the 1,115-firm made-up file both give 0.06283 (standard error 0.01352) and the same share; on 20,000 firms both give 0.0492. Four more errors planted by the checker were each caught: the sample of Figure 3B (firms with assets only), weights by number of workers, standardization within each province, and industry effects on two-digit Chinese codes. It added the switch for the second reading of the standardization (section 6); the default and every output stayed the same.

## 5. What it does not do
- It was never run on the authors' data, so it does not show that 8.3 points or 8.6 percent come out. No number of the paper was reproduced.
- It does not rebuild the headline of Table 1 (an IFR count, sold under licence) or the 38 percent yearly growth of the robot stock.
- It does not rebuild Figure 3B, Table 2 or the worker-level results, though the same code would serve Figure 3B with another regressor.

## 6. Choices the paper does not state
- Industry grouping: the 12 IFR industries (p. 81), through our own concordance of Chinese industry codes; the labels of Appendix Figure A2 guided the groups. Alternative switch: two-digit Chinese codes.
- Sample of the standardization: all firms with a worker count (as Stata's standard command does). Alternatives: the regression sample, or (a second reading of the axis label "log Workers 2015 (residual)") the part of log workers left after the fixed effects, standardized. On the 1,115-firm made-up file the last gives 0.060 against 0.063, so it is a switch, run only as a diagnostic.
- Weights: none; the paper names none, and the printed standard deviation of the robot question fits an unweighted mean.
- Robust standard errors: HC1 (Stata's "robust"). Alternative: HC0.
- Column names: descriptive names, because the real ones are not known. All are in `code/settings.json` and `out/choices.tsv`.

## 7. How to get the data
The CEES firm data of the 2016 wave are held by the survey's data archive at the Hong Kong University of Science and Technology (https://cep.hkust.edu.hk/news/data-archive-china-employer-employee-survey-cees). Access needs a signed Data Use Application and Agreement Form and approval. Nothing was obtained in this improvement. The repository holds no data.

## 8. How to run it
Python 3.11 with numpy 1.26, pandas 2.2 and statsmodels 0.14 (statsmodels for the tests only). From the folder `improved/`:

    python3 test/run_tests.py scratch          # makes the made-up files in scratch/, runs the tests and the planted errors
    python3 code/run_all.py scratch/fake1115 out   # the chain on the 1,115-firm made-up file

With the survey data: put the firm file (named in `code/settings.json`, csv or Stata) and `cic2_to_ifr12.tsv` in one folder, set the column names in `code/settings.json`, then run `python3 code/run_all.py <that folder> out`. Run on `inputs/` as it is here, the chain stops with a message that the firm file is not there.

## 9. Files
- `improved/code/`: the chain (`pipeline.py`, `run_all.py`) and every open choice (`settings.json`).
- `improved/inputs/`: our own concordance of Chinese industry codes to the 12 IFR industries (`cic2_to_ifr12.tsv`) and the list of sources (`SOURCES.tsv`). No data.
- `improved/test/`: the made-up file generator and the tests with the planted errors.
- `improved/out/`: outputs on the 1,115-firm made-up file, the test results, and a note on how they were made.
