# Agent instructions

This repo is Jinhee Paeng's academic homepage (al-folio v1, Jekyll). A push to `main` deploys it with `.github/workflows/deploy.yml`.
Read `EDITING.md` first. It tells you where each piece of content lives.

## Rules

1. **CV edit → ask about news.** CV content is `_data/cv.yml` and `_bibliography/papers.bib` (both feed the CV page and the CV PDF).
   After you change CV content, ask the user before you finish: "Do you want a news item about this on the home page?"
   Give a one- or two-sentence draft with it. Ask once per set of changes.
   - Yes: add `_news/YYYY-MM-DD-short-name.md` in the format of `EDITING.md` → News, with the user's wording.
   - No, or no answer: do not add a news item.
   News shows at the bottom of the home page. It is not a nav tab.
2. **Generated files.** Do not edit `assets/pdf/CV.pdf` or `cv/build/`. `bin/build_cv.py` makes them.
   Change the PDF look in `cv/cv.tex` and the PDF section order in `ORDER` at the top of `bin/build_cv.py`.
   Until `deploy.yml` builds the PDF (see `EDITING.md` → CV PDF, "Not finished yet"), run `python3 bin/build_cv.py` after a CV edit and commit `assets/pdf/CV.pdf`.
