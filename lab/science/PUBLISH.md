# How to publish this research so the credit is yours

*16 Dec 2026. The repository is public and anyone can read it; what fixes the credit is a named, timestamped, citable record. Four things do that, in this order. Each step says who can do it (the owner: a sign-in is needed; the engineer: can be prepared from here).*

## The gap today

- Done 16 Dec 2026: the report's byline, `CITATION.cff`, `LICENSE` and both READMEs name Wesley van der Stoep, with a ready citation and BibTeX entry. ORCID 0009-0006-4074-5295 registered and added the same day. Still open: the affiliation line (own company or "independent researcher").
- The GitHub history is a timestamp (first push 16 Dec 2026 09:18 UTC), but a Git history is not a citable record and the commits carry a generic author name.
- Done 16 Dec 2026: Zenodo record for release v0.1, DOI 10.5281/zenodo.25306998; concept DOI (all versions) 10.5281/zenodo.25306997, https://zenodo.org/records/25306998. Still open: arXiv or OSF Preprints.

## Step 1: put your name on it (today, 15 minutes, owner + engineer)

Decide three things and tell the engineer:

1. **Your name as it should appear** on the report, the citation file and the licence (the same spelling everywhere).
2. **An ORCID iD** (free, 3 minutes at https://orcid.org/register). It is the one identifier every journal, arXiv and Zenodo link a person to; it is what makes "this is the same author" machine-checkable.
3. **An affiliation line** or "independent researcher" (both are normal on arXiv).

Then the engineer changes, in one commit: the byline of `REPORT.md` (and the PDF), `authors` in `CITATION.cff` (name, ORCID), the copyright line in `LICENSE`, the "Licence and citation" section of the README (a ready-to-paste citation), and the model card on Hugging Face. From that commit on, every copy of the work carries your name and the attribution licences (MIT for code, CC BY 4.0 for the report, notes and data) require anyone who reuses it to keep it.

## Step 2: a DOI with a date (today, 20 minutes, owner)

Zenodo (CERN's open archive) gives a citable DOI to a GitHub release in minutes, needs no reviewer and no endorsement, and the record is kept permanently with its date. This is the earliest formal priority record you can have.

1. Sign in at https://zenodo.org with the GitHub account that owns `Wvdstoep/living-net`.
2. Zenodo: account menu, **GitHub**, switch `living-net` **on**.
3. GitHub: **Releases**, **Draft a new release**, tag `v0.1`, title and text from `RELEASE-v0.1.md` (prepared beside this file), **Publish release**.
4. Within minutes Zenodo shows the record: open it, check the author (your name and ORCID; edit the record if it took them from `CITATION.cff` wrongly), the licence, and **Publish** on Zenodo if it asks.
5. Send the engineer the DOI (looks like `10.5281/zenodo.NNNNNNN`). It goes into `CITATION.cff`, the README and the report's first page, and the badge into the README.

Every later release (`v0.2` when life 11 reaches day 32 and the seed table is final) gets its own version DOI under the same concept DOI; citations to the concept DOI always resolve to the newest version.

## Step 3: arXiv (this week, owner; the engineer prepares the package)

arXiv is where the research community looks; an arXiv id with its submission date is the priority record scientists recognise. The package is in `ARXIV.md`: title, abstract (1708 characters, under the 1920 limit), categories (cs.AI, cross-list cs.RO and cs.NE), comments line, licence (CC BY 4.0), and the PDF `REPORT.pdf`.

1. Account at https://arxiv.org/user/register with your ORCID linked.
2. **Endorsement.** A first submission to cs.AI needs an endorsement from someone who has submitted there. Ask one person from the groups in `OUTREACH.md` (send the PDF and the repository; the request is a standard arXiv form they receive by mail). cs.NE and cs.RO have the same rule. Without an endorser, submit first to Zenodo (step 2) and to a preprint server without endorsement: **OSF Preprints** (https://osf.io/preprints, free, DOI, no endorsement) or **Research Square**; the arXiv version can follow later and cite the DOI.
3. Submit: upload `REPORT.pdf` (or the Markdown rendered through pandoc), paste the abstract, choose the categories, pick **CC BY 4.0**, put the Zenodo DOI in the comments line ("Code, data and notebook: doi:10.5281/zenodo.NNNNNNN").
4. arXiv announces on the next weekday evening (US Eastern). From then on the paper has an id (`arXiv:2612.NNNNN`) and the date is fixed.

**When to submit.** Draft 1 is submittable now as a methods report with the controls (section 6.6) and the three-birth cohort marked in progress (section 6.7). A v2 with the final life 11 table replaces it on arXiv (versions are kept; the first date stays). Submitting now fixes the date; waiting for day 32 (about 18 Dec) makes the first version the complete one. Either is defensible; the Zenodo DOI of step 2 holds the date either way.

## Step 4: the pre-registration on record (optional, 10 minutes, owner)

`lab/LIFE11-NOTES.md` states life 11's predictions (P1 to P6) before its batteries. A time-stamped copy outside your own repository makes it a pre-registration a reviewer accepts: OSF Registrations (https://osf.io, "Create a registration", upload the file, choose the "Open-Ended Registration" form). It gets its own DOI and a frozen timestamp. Do the same for life 12's plan before its birth.

## What the engineer can do without a sign-in (and will, on your word)

- Change the byline, `CITATION.cff`, `LICENSE`, README and the Hugging Face model card to your name and ORCID; re-render the PDF.
- Prepare the GitHub release text (`RELEASE-v0.1.md`, done) and the arXiv package (`ARXIV.md`, done).
- Add the DOI everywhere once you send it, and the Zenodo badge to the README.
- Keep the notebook, the tables and the report in step with life 11, and make the v0.2 release text at day 32.

## What the engineer cannot do

Sign in to Zenodo, GitHub releases, arXiv, ORCID or OSF as you, or ask an endorser in your name. Those four sign-ins are the whole of your part.

## In one line

Name + ORCID in the files (today), a Zenodo DOI from a GitHub release (today), arXiv with an endorser or OSF Preprints without one (this week), the life-11 plan registered on OSF (optional). After that, anyone who publishes from this repository without citing you is in breach of the licence and behind your dated record.

## Status (16 Dec 2026, 21:4x UTC)

Name, ORCID, Zenodo DOI (with CC BY 4.0 and the copyright line on the record) are done. The OSF preprint is prepared in `OSF.md` and waits for life 11's day 32 (about 18 Dec); `build_pdf.sh` renders the PDF with one title block and a footer carrying the DOI.
