# Improvement of "The Rise of Robots in China" (Cheng, Jia, Li and Li)

Journal of Economic Perspectives 33(2), 71-88, Spring 2019, https://doi.org/10.1257/jep.33.2.71.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
by the census project, from a firm file of the China Employer-Employee Survey (2016 wave) to the share of firms that used robots in 2015 and the
Figure 3A estimate of robot adoption on firm size. It was tested on made-up firm files only and was never run on the authors' data. Everything is
in `improved/`. It holds none of the authors' materials and no input data.

## Where to get the original materials

- **The paper**: https://doi.org/10.1257/jep.33.2.71, with its online appendix (https://www.aeaweb.org/articles/materials/10667). The authors'
  replication package at openICPSR (project 114032) holds no code and no data. Section 2 of the report lists the places searched.
- **China Employer-Employee Survey (CEES), 2016 wave, firm file**: restricted, through the survey's data archive at the Hong Kong University of
  Science and Technology (https://cep.hkust.edu.hk/news/data-archive-china-employer-employee-survey-cees), after a signed Data Use Application
  and Agreement Form is approved.
- **Industry concordance**: the table from Chinese two-digit industry codes to the 12 industries of the International Federation of Robotics is
  our own (`improved/inputs/cic2_to_ifr12.tsv`); the authors did not print theirs.

## Running

Python 3 with numpy and pandas (statsmodels for the tests). From `improved/`:

    python3 test/run_tests.py scratch              # made-up files, tests and planted errors, a few seconds
    python3 code/run_all.py scratch/fake1115 out   # the chain on the 1,115-firm made-up file

With the survey data: put the firm file and `cic2_to_ifr12.tsv` in one folder, set the column names in `code/settings.json`, and run
`python3 code/run_all.py <that folder> out`.
