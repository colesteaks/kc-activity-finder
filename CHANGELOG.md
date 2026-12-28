# Changelog

Releases follow Semantic Versioning for the skill instructions, executable contracts and helpers. Daily activity observations are timestamped data, not new software releases.

## Unreleased

### Fixed

- Read every page of Johnson County Library's calendar. Its API does not return events in date order, so the old five-page cap read 500 of 992 events and returned nothing before January 16.
- Follow a redirect between a site's bare domain and its `www.` twin after checking the twin's robots rules, and name the destination host when any other cross-host redirect is refused. This makes the Kansas City Public Library outage that began December 10 either recover or explain itself.
- List only Kauffman Stadium games as Kansas City Royals home games; spring training in Surprise, Arizona is excluded.
- Hide menu offers and closure notices from browsing and RSS, drop the "Copy of" prefix from duplicated listings so they merge, and stop repeating New Year's Eve parties on January 1. Offers stay in the inventory.

### Added

- Martin City Telegraph, KC Parent and The Community Voice calendars, with fixes for a Mountain Time site clock, venues written into titles, and Wichita events. Matching untimed area listings now merge into the timed one.
- `references/source-audit-2026-12-28.md`: candidate Kansas City sources, plus options for KC Parks and the Mavericks.

## [1.2.1] - 2026-12-06

### Fixed

- Encode repeated offering URL prefixes in a version 3 browse bundle (shrinking `web/bundle.min.json` from 972,620 bytes to 865,431 bytes on the baseline snapshot while keeping `v2`/`v1` reader compatibility, lossless URL reconstruction, and stable offering IDs) and add a 1 MB soft warning / 2 MB hard ceiling so seasonal event surges do not halt daily refreshes.
- Fix scheduled `collect` pushes to the `data` branch so GitHub Actions commits cleanly on top of `origin/data` instead of overwriting history and failing with a `non-fast-forward` error; add a short artifact-registration settle delay before `actions/deploy-pages`.
- Incorporate W49 verified park visitor-hours updates (`weston-bend`, `rock-bridge`) and refresh `web/bundle.min.json` on `main`.

## [1.2.0] - 2026-11-25

- Add an index-first `scripts/query_inventory.py` lookup (supporting both v2 relational `web/bundle.min.json` and `web/activities.json`), discovery `hints`, two-tier geo metadata (`corridor`, `subregion`, `drive_band`, `amtrak_accessible`), depth-tiered coverage metrics, reusable platform adapters (`ics`, `rss`, `localist`, `bibliocommons`, `libnet`, `livewhale`, `tribe`, `mlb_schedule`, `mdc`, HTTP 308 redirects, `tnew`, `downtown`), fuzzy cross-source corroboration, a compact `< 1 MB` v2 `web/bundle.min.json`, and 13 static RSS feeds. Audience and price hints stay labeled and do not overwrite verified ages or prices.
- Expand verified official calendars across all 11 Tier 1–3 corridors (Kansas City metro, Lawrence, Columbia, Bentonville/NWA, surrounding areas, Topeka & Flint Hills, St. Joseph & Pony Express, Omaha, Des Moines, Springfield & Ozarks, Wichita & Hutchinson) and US Census-geocode 43 places while leaving 403/429 and robots denials blocked.
- Add consumer presets (`Standouts`, `Kids & family`, `Likely free`, `Outdoors`, `Day trip`, `Weekend trip`, `Amtrak day trip`, `Saved`), browser shortlist, and `.ics` export in `web/`.
- Split daily collection onto the `data` branch and overlay collected snapshots onto GitHub Pages deployments; exclude maintenance archives from skill release packages to keep uncompressed bundles well under 25 MiB.

## [1.1.0] - 2026-11-07

- Repair KC weekend recall through full public KC Daily archive/source-link extraction, current-issue discovery, independent roundup benchmarks and a weekly recall check.
- Add Visit KC's dated public API and map markers, library Load More pagination, venue/opera/Squarespace adapters and guarded first-party event captures. Preserve untouched sources during selected refreshes.
- Decode compressed HTTP correctly, report access challenges, group repeated dates, make menu promotions optional and show actual coverage gaps beside results.

## [1.0.1] - 2026-11-07

### Fixed

- Use an explicit GitHub `/tree/v1.0.1` URL for version-pinned installation. The current public Skills CLI 1.7.6 interprets `owner/repo@v1.0.0` as a skill selector, installs the default branch and returns a missing-skill error. The explicit tag URL was tested and records the correct Git ref in the install lock.
- Check recommended installation URLs in regression tests and perform a public tag-pinned installation in the release workflow before publishing assets.

The v1.0.0 tag and assets remain unchanged. Existing v1.0.0 users can use its explicit `/tree/v1.0.0` URL, or install this patch. Skill research behavior is unchanged.

## [1.0.0] - 2026-11-07

First public, versioned Agent Skills release of KC Activity Finder.

### Included

- First-party research workflow: source graph, deep sweep, capture, broader search, deduplication, party-fit ranking, adversarial review and recommendations.
- Broad adult, child and family discovery across Kansas City and regional destinations, with separate weekend and advance-registration workflows.
- Evergreen places, facility/ground/gate hours, seasonal rules, amenity restrictions and coordinate provenance.
- Destination-first day-trip planning, reusable prompts and deterministic driving/itinerary feasibility checks.
- Executable research ledger, schemas, scoring methodology, fictional examples, regression tests and maintenance instructions.
- Agent Skills metadata, MIT licensing for original project material, a self-contained ZIP, per-file release manifest and SHA-256 checksums.
- Tagged-release automation with validation and clean-extraction smoke checks before publication.

### Requirements and limits

- Python 3.11+ and `requirements.txt` for core helpers; live discovery needs host-provided browsing and optional routing tools. Install `requirements-collector.txt` for collection/maintenance tests and Node.js for JavaScript tests.
- Bundled activity/source data is a frozen, timestamped snapshot. Recheck current official facts or use the live site as discovery input; a version pin does not pin live event availability.
- The maintained authoritative graph starts with the preserved single newsletter seed. Approved supplemental routes and broader search improve coverage, but neither the release nor the automated collector promises exhaustive discovery.
- The artifact is an Agent Skills folder. Host installation/upload support varies; installing it does not automatically connect APIs, schedule automations, make bookings or add a ChatGPT app.
