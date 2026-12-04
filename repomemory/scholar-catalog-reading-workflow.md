# Scholar Catalog reading workflow

> **Superseded workflow:** The 2026-11-14 QuickRead description below is retained as history.
> The later canonical reading design uses a source-bound Research Profile after parsing,
> screening, and a shared PaperSkeleton for deep reading. The RSTV4 collection worker schedules
> Skeleton for `DIRECT`, `METHOD_DATA`, and `RELEVANT` screening results; explicit requests
> are another route. Legacy QuickRead retirement is activated per Catalog database and preserves
> the historical records. Check the active Catalog and worker release before stating runtime
> status. See the [RSTV4 retirement decision](../../RSTV4/docs/adr/0002-retire-quickread-single-source-paperskeleton.md),
> [collection worker](../../RSTV4/src/rstv4/acquisition_worker.py), and the
> [automatic pipeline rule](../rules/scholar-pipeline-execution.md). Scientific approval remains
> separate from automatic processing.

Recorded 2026-11-14.

## Before QuickRead

1. Import or discover papers via DOI, BibTeX, literature search, or local PDF. Reuse matching Catalog records and keep source provenance.
2. Complete the bibliographic record before initial reading where evidence is available. Capture title, DOI, authors, publication year, abstract, and available venue or source links. A known DOI can resolve bibliographic metadata. BibTeX and search may supply fields directly. In a PDF identity review, a source annotation can confirm and fill the DOI or title. Keep a missing or unconfirmed field explicit. A verified PDF can support reading with a missing DOI.
3. Reuse a registered original PDF when eligible, or acquire and register the correct original. Verify file integrity and paper identity using DOI or title evidence. Route mismatches or uncertain identity to review.
4. Parse the original with MinerU. Publish located text blocks, tables, equations, captions, and references only after the parser quality checks pass. Reference DOI resolution is a separate discovery path that can add cited candidates back to intake.

## Reading and downstream work

5. QuickRead uses full text to publish initial understanding, themes, source evidence and a reading disposition. Initial reading may be sufficient, recommend deeper reading, or identify missing information.
6. An explicit deep-reading request starts PaperSkeleton extraction. Content refinement organizes the Skeleton into a published view. Purpose assessment evaluates it for the specified research use.
7. Observatory's full-chain completion metric ends at a published purpose assessment on the current source.

## Observed implementation and coverage

Catalog can ingest bibliographic metadata during DOI, BibTeX, and search collection intake, and supports source-based DOI or title correction in PDF review. The current QuickRead gate checks the source and parse prerequisites. Comprehensive bibliographic completion across the library has not been implemented as a gate.

The read-only Catalog check on 2026-11-14 found 1,197 main-library papers. Of these, 80 had a DOI, 80 had authors, 80 had a publication year, and none had a nonblank value in the dedicated abstract field. The Observatory basic-information bar currently counts paper records. Display metadata coverage separately from paper intake if this panel is extended.

Source references in RSTV4: `src/rstv4/acquisition_worker.py`, `src/rstv4/catalog_annotations.py`, `src/rstv4/catalog_reading.py`, and `docs/catalog-paperskeleton-bound-workflow.md`.

## Pre-QuickRead metadata lookup

The reading CLI checks metadata after PDF and parse verification and before the first inference call for a QuickRead job. A known DOI goes to Crossref's works endpoint. A title query only yields candidates. Automatic DOI assignment requires an exact normalized title, corroborating full author names and publication year, and a unique compatible candidate in the response. Confirmed Catalog authors and year are used when available. The verified first-page front matter can also corroborate an otherwise incomplete record when it contains the returned full author names and publication year. Identity collisions and unresolved matches are recorded for review. Already populated Catalog fields are preserved.

When Crossref includes an author abstract it is saved as plain text. The fallback is an explicitly identified Abstract section from the verified parsing result, with block and page evidence. Otherwise the field stays empty. A metadata lookup issue does not block the reading job, and the same source and bibliography are not repeatedly queried on model retries.

Existing completed readings are outside this step. The change applies as the reading worker starts its remaining and future QuickRead jobs.
