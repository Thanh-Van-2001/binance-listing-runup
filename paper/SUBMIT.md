# Digital Finance (Springer Nature): submission checklist for the listing-leakage paper

Status 2026-12-07: ready except for the author's steps below. Nothing has been committed, pushed, deposited, emailed
or submitted.

PDF: `D:\holy_grail\out\DigitalFinance_listing_leakage_DRAFT.pdf` (21 pages, sn-jnl single column).

Source and build:
- Source: `paper/main.tex`, with its numbers in `generated/values.tex`.
- Build: `python scripts/build.py`. It regenerates every number, table and figure from `paper/inputs/`. The current
  build has 0 errors, 0 undefined references and no overfull boxes.
- File to upload: `paper/submission/main_flat.tex`. It is a single file with the .bbl inlined; the class, style and
  figure files are copied next to it. It compiles on its own; this was tested.

## Author decisions applied

| Item | As it stands in the PDF |
|---|---|
| Competing interests | "The author is the founder of Talyxion, a company active in crypto-asset trading." |
| Generative AI | Claude Opus 5.5 (Anthropic), used Nov-Dec 2026; short 3-sentence statement, plus one pointer sentence in Methods (Sect. 5.5) |
| ORCID | 0009-0002-5287-5741, printed as text next to the author name. The class's `\orcid` logo needs an EPS file that pdflatex cannot include |
| Heading | "Statements and Declarations" |
| Repository | Described as public with full git history and archived at Zenodo. The DOI placeholder is the only red text left |

## Author's remaining steps (the only open items)

1. **Make the repo public.** Push `D:\holy_grail\research\listing_leakage` (its own git repo) with its full history to a
   public GitHub repository. Before pushing:
   - Commit the working tree. Many files are still untracked: DEVIATIONS.md, `paper/`, `code/build_events_d1.py`,
     `code/run_d1.sh` and the edited `.gitignore`.
   - Check `git status --ignored`. The following must stay ignored: `paper/inputs/data/announcements.json`,
     `paper/inputs/data/gate_pairs.json`, `paper/inputs/data_meta.tgz` and the LaTeX build files.
   - The new `.gitignore` anchors `/data/` and `/logs/`, so the derived inputs under `paper/inputs/` are now included
     (about 3.7 MB). The old pattern `data/` had excluded them.
   - Optional: the run scripts contain the server path `/mnt/data1/thanh/...` and the host name "titan". This is
     harmless, but you can replace them with placeholders if you prefer.
2. **Zenodo.** Connect the GitHub repo to Zenodo and make a release. Zenodo archives the release and mints a DOI.
3. **DOI into the paper.** In `paper/main.tex`, replace both `\confirm{DOI to be added on deposit}` (under Data
   availability and Code availability) with the DOI. Then run `python scripts/build.py`, which refreshes the PDF and
   `submission/main_flat.tex`. Check that no red text remains.
4. **Submit.** Submit through the journal's system. Choose the subscription route; do not choose Open Choice. Upload
   `submission/main_flat.tex` with `sn-jnl.cls`, `sn-apacite.bst`, `apacite.sty`, `english.apc` and `generated/*.pdf`,
   plus the PDF. Enter the ORCID in the system.

## Data redistribution (checked 2026-12-07)

- **Gate.io** User Agreement, clause 16 (last updated 22 July 2026): all IP in material provided with the Services
  belongs to Gate. Users get "a limited, non-exclusive, non-sublicensable, and non-transferable license ... for
  non-commercial or personal use". Nothing grants redistribution.
- **Binance**:
  - The Vision Dataset Terms v1.0 (26 Aug 2026) cover data.binance.vision "and associated endpoints". They license the
    data under CC BY-NC-SA 4.0: academic research is allowed, commercial use is excluded, and redistributed derivative
    works need attribution and the same licence.
  - The general Terms of Use page could not be read (it did not render).
  - The klines here came from the REST API, so which terms apply is not clear.
- **Decision: do not redistribute raw data.**
  - Raw Gate candles (data/gate1h, data/gate4h on titan, 1.8 GB) and Binance klines were never in the repo. They stay
    out (`/data/` ignored).
  - The raw announcement feed with article bodies (`announcements.json`) and Gate's pair list (`gate_pairs.json`) are
    now git-ignored.
  - The code re-downloads all of it.
  - `paper/inputs/raw_sha256.txt` holds SHA-256 checksums of all 4,009 raw files. They were computed on titan, and the
    local copies match.
- What the public repo contains: derived files only.
  - Event lists, and `announcement_index.json` (titles and release times only).
  - Per-event abnormal returns, placebo draws, result JSONs and logs.
  - `news_check.csv`, with its source URLs.
- `make_numbers.py` now reads `announcement_index.json` instead of the full feed. All 2,321 earlier values are
  byte-identical after the switch.
- The Data availability statement says this. It also says Gate serves only about one year of hourly history, so a
  later download cannot reach the start of the hourly sample.
- To be safe, release the Zenodo deposit under CC BY-NC-SA 4.0 with attribution to Binance and Gate.io. This is
  compatible with the Vision terms.

## Journal requirements (link.springer.com/journal/42521, checked 2026-12-07)

| Requirement | Status |
|---|---|
| sn-jnl template; single .tex for upload | v3.1 `[pdflatex,sn-apa]`; `submission/main_flat.tex` |
| Abstract 150-250 words | about 242 (script count) |
| 4-6 keywords; classification codes | 6 keywords; JEL G14, G15, G18 |
| Statements and Declarations (funding, competing interests, ethics, consent, data, materials, code, author contributions) | all present |
| Data availability statement (mandatory) | present; DOI pending (step 3) |
| LLM use documented in Methods | Sect. 5.5 plus Declarations |
| Length limit | none stated |
| Fees | Hybrid journal. **Subscription route: no APC, no submission fee.** Open Choice APC is GBP 2690 / USD 3590 / EUR 2990 (+VAT), paid only if chosen after acceptance |

## What changed in this round

- **News check (pre-registered, descriptive).** Done for the ten largest 4-hour run-ups. Results are in Table C3, the
  Discussion (Sect. 7.1) and the Conclusion; the sources are in `inputs/news_check.csv`.
  - 6/10 had other coin-specific news inside the window:
    - Upbit/Bithumb listings (MOCA);
    - Coinbase support plus an Upbit listing (FLOCK);
    - Binance's own spot-listing announcement (BABYDOGE);
    - BNB Chain Foundation buys (SKYAI);
    - a Coinone listing (PORT3);
    - a Franklin Templeton post (WIF).
  - 2/10 were unclear, continuing earlier news (ZEREBRO, PONS). 2/10 had none found (GRASS, DEGEN).
  - No public leak of a Binance announcement was found inside any window. For WIF, a "binance-insider" wallet rumour
    circulated a week earlier.
  - These are descriptive results only; no estimate changed.
- **D4 (new deviation, found by the news check).**
  - The bug: prefixed spot tickers (1MBABYDOGE, 1000SATS) are not stripped. The coin's S event is lost, and a perpetual
    launched hours later is typed F, with Binance's spot announcement inside its window.
  - Affected events: BABYDOGE in the 4-hour sample; SATS and BABYDOGE in D1; none in the hourly sample.
  - Not fixed. The exploratory sensitivity is in Table 5: the 4-hour mean is +6.0% (p = 0.008) without BABYDOGE, and
    type F is +8.4% (p = 0.006).
  - Logged in DEVIATIONS.md and Appendix B.
- **Félez-Viñas et al. re-check.** The revised working paper (thesis chapter 5, Johnson 2026, UTS; the paper is under
  review at JFQA) says "insider trading occurs in 28-48% of listings in our sample", with at least $30 million in
  profits. The first 2022 version reported 10-25% of Coinbase listings. The text now gives both figures. SSRN itself
  blocks automated access (Cloudflare), so the source was the thesis PDF on opus.lib.uts.edu.au, handle
  10453/195952.

## Integrity notes (unchanged)

- H1 on the hourly sample is the only confirmatory test. It is a null (n = 11, p = 0.786; MDE about 6%). The 4-hour
  sample is the pre-registered secondary sample.
- H2's window contains the announcement. It is reported as specified, with the mismatch flagged (Sect. 6.4).
- Deviations D1-D4 are all post-results; only D1 is corrected, in a separate run. The original 4-hour result stays the
  secondary result.
- The fresh-sample check is not available: 0 qualifying events after 2026-09-24.
- There was no external registry; the public git history is the evidence for the timeline.
- The September 2026 exploration overlaps the 4-hour sample in time.
