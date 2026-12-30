# Market data v1

The public reference universe is catalogue-v1. Its original market_data flag describes the embedded data in that immutable release. The separate data service reports current capabilities. No vendor feed or licensed historical release is installed.

## Approved fictional reference policy

cycle-v1 generates fictional-inr-v1 independently for each instrument and calendar date. January 1, 1900 anchors a 120-calendar-day cycle. A piecewise trend grows from zero to +1,000 basis points at day 50, falls to +200 at day 60 and decays to zero by the next cycle. A SHA-256 digest of generator, stable instrument ID and date selects an inclusive integer basis point offset. This stateless stream never reads life-event random state. Apply the combined basis points to the reference with Decimal and round once half-even to INR paise.

| Instrument | Reference INR | Noise bound | Observation |
|---|---:|---:|---|
| edu-001 | 800 | ±2% | stock close |
| edu-002 | 100 | ±0.6% | fund NAV |
| edu-003 | 250 | ±1% | ETF close |
| edu-004 | 1,000 | none | minimum deposit under fixed 6% simple annual 12-month terms |
| edu-005 | 1,000 | ±0.3% | clean price per denomination with contractual terms |
| edu-006 | 6,000 | ±1% | gold reference per gram |

fictional-ist-v1 uses fixed UTC+05:30 for the simulated Asia/Kolkata clock from 1900 through 2299. Weekends, January 1 and additional manifest holidays are closed. Effective at 15:30 and published at 16:00 except NAV at 18:00 and 21:00 and daily deposit offers at 00:00. Times are educational conventions. No forecasts, actual exchange history, interest or maturity proceeds.

## Resolution and ingestion

published-v1 takes an aware cutoff. Session reads use midnight on the earlier of the verified current date and exclusive end minus one day. The server ignores user-supplied session cutoffs. Prior sessions can view synthetic references without pinning a new engine or writing checkpoints. Latest means the first scheduled published day looking back, including a closed weekend or a still-unpublished close. Missing expected records return a gap and never fall back. The trailing window is capped at 90 calendar days, clipped to coverage. Latest may predate a short window. A decision outside coverage is unavailable. Original and correction must individually be effective and published by the cutoff.

Archive.ingest is an internal offline boundary. An operator must first verify licensing and provenance independently and supply the exact source, licence, version and approved SHA-256 of the canonical JSON envelope. No public upload route. The envelope contains manifest and records. Each record checksum covers its normalized JSON except checksum, with sorted keys and compact separators. Pin calendar, coverage, catalogue, pricing, source and instrument set. Validate timestamps, positive INR strings, optional stock/ETF OHLCV including close, class terms and predecessor chains. Only fully validated tuples enter the read-only index. Identical reimport is idempotent. A new vintage must carry complete earlier revisions for as-of replay. Fixtures are original fictional observations only. Storage is process-local. Durable licensed retention and provider onboarding remain future work.
