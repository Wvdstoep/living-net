# OSF Preprints: the submission, ready to paste

*Prepared 16 Dec 2026. To be submitted by the author after life 11 has reached day 32 (about 18 Dec 2026), with the final three-birth table in section 6.7. OSF Preprints needs no endorsement, mints its own DOI and keeps every version with its date.*

## Before submitting (the engineer does steps 1 and 2 when life 11 is done)

1. `python3 lab/science/seeds_summary.py` on the pod; section 6.7 of `REPORT.md` gets the final table (days 4 to 32) and loses "in progress"; the abstract sentence on life 11 gets the final result.
2. `sh build_pdf.sh` (from `lab/science`) renders `REPORT.pdf`; push; a GitHub release `v0.2` gives a new Zenodo version DOI under the same concept DOI.
3. Check the PDF once yourself: first page, section 6.7, the references.

## Account (once, 2 minutes)

Go to https://osf.io and choose **Sign in with ORCID**. The OSF account is then tied to ORCID 0009-0006-4074-5295, and the preprint shows your iD.

## The form

Start at https://osf.io/preprints/osf and click **Add a preprint**. Server: **OSF Preprints** (the general server: any subject, no endorsement).

**Title**

One network that lives: ten lives of a sound-only agent raised by a simulated family

**Abstract**

Copy the "Abstract" section of `REPORT.md` as it stands on the day you submit (the life-11 sentence will then carry the final result).

**Preprint file**

`lab/science/REPORT.pdf` (download it from GitHub: https://github.com/Wvdstoep/living-net/raw/main/lab/science/REPORT.pdf).

**License**

CC-By Attribution 4.0 International. Copyright holder: Wesley van der Stoep. Year: 2026.

**Subjects** (OSF uses the bepress taxonomy; pick these three)

- Physical Sciences and Mathematics > Computer Sciences > Artificial Intelligence and Robotics
- Life Sciences > Neuroscience and Neurobiology > Computational Neuroscience
- Social and Behavioral Sciences > Psychology > Developmental Psychology

**Tags**

developmental robotics; artificial life; embodied cognition; language acquisition; recurrent neural network; simulated environment; infant development; help-seeking; word learning; lifelong learning

**Original publication date**

Leave empty (not published in a journal).

**DOI of the published article**

Leave empty.

**Authors**

Wesley van der Stoep (you, bibliographic). Nobody else is an author. Claude's role is stated in the report's byline, not as an author: preprint servers and journals do not accept an AI as an author.

**Conflict of interest**

"No, the author has no conflict of interest to declare." If your company is paid for or sells anything built on this work, choose "Yes" and write one line saying so.

**Public data**

Available. Links, one per line:

- https://doi.org/10.5281/zenodo.25306997
- https://github.com/Wvdstoep/living-net
- https://huggingface.co/datasets/Pietje/living-net-data

Description: "Every life's run log and test results (lab/science/data), the generated tables (TABLES.md, data/seeds/SEEDS.md), the lived days as JSON on Hugging Face, the lab notebook (lab/BUILDLOG.md). Photographs of the author's home and raw voice recordings are not published."

**Preregistration**

Choose **Available** only if you have registered life 11's predictions on OSF first (PUBLISH.md step 4; then give that registration's link and "Analysis plan"). Otherwise choose **No** and write: "Lives 1 to 10 were not preregistered (report, section 7, point 4). The predictions for life 11 (lab/LIFE11-NOTES.md, P1 to P6) were written before its first battery and are in the repository's dated history."

**Supplemental materials**

Link the OSF project the server offers to create, or leave it empty; the code and data are already linked above.

## After submitting

- OSF Preprints checks submissions (usually within a day or two). Once it is public, send the engineer the preprint's DOI (`10.31219/osf.io/xxxxx`); it goes into `CITATION.cff`, the README and the Zenodo record's "related works".
- Later versions (for example after life 12) are uploaded as a new version of the same preprint; the first date stays.
