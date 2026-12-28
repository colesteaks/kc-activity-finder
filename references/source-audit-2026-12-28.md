# Kansas City source audit · December 28, 2026

The first three candidates passed a [live, read-only probe](https://github.com/colesteaks/kc-activity-finder/actions/runs/52318501290) with the project's collector and are registered on this branch. The rest are unprobed leads. "Observed" means the page or feed was read that day, unless a stored copy is noted.

## Blocked or failing sources

| Source | Finding | Path |
| --- | --- | --- |
| KC Parks | Refused only sometimes. The API answered in 46 of 53 saved snapshots (16 events on December 28). It returned HTTP 403 on November 7 and on December 20, 21 and 27. | No change needed. Rows from a refused day show "Needs a fresh check" until the next good run. The API carries dated events, not the class catalog, which is published as seasonal PDF guides. |
| Kansas City Mavericks | Blocked. GitHub-hosted runs get HTTP 403 or 405 on `robots.txt` itself, so nothing else is requested. Four of 53 snapshots captured any games, the last on November 25. | The club publishes a subscribable home-game calendar, `https://kcmavericks.com/schedule-home.ics` (20 games observed). It sits on the same host, so the daily job would most likely be refused too. Do not disguise the collector or route around the refusal. Options: ask the club to allow the collector, or have the owner refresh that feed from their own computer in the weekly pass. |
| Kansas City Public Library | The calendar has redirected to a different host since December 10. The probe identified it as `calendar.kclibrary.org`. | Review the new calendar, then point the registry at it. The event list there has not been read yet, so the adapter is unknown. |

Ticketmaster's Discovery API would cover Cable Dahmer Arena (Mavericks, Comets) and other ticketed venues, and this repository already has an adapter. It needs a developer key. Its [terms](https://developer.ticketmaster.com/support/terms-of-use/) bar deriving revenue from the API and allow Ticketmaster to limit bulk calls not driven by users, which conflicts with the affiliate idea in `affiliate-opportunities.md`. Owner decision.

## Candidates, best first

| Source | Why | Evidence | Adapter |
| --- | --- | --- | --- |
| [Martin City Telegraph calendar](https://martincitytelegraph.com/calendar/) | South KC, Grandview, Belton, Raymore; many family events and start times | 35 events for December, listings into January; public `.ics` export | Existing `tribe` or `ics` |
| [KC Parent](https://kcparent.com/events/?ical=1) | Aimed at families | Valid `.ics`, 30 events, but only a stored spring 2026 copy was readable; some events tagged with Denver time | Existing `ics`; check the time zone |
| [The Community Voice](https://www.communityvoiceks.com/communityevents/?ical=1) | Community, arts and race events in KC and Wichita | Valid `.ics`, 14 events through November 2027 | Existing `ics`, plus city-to-region routing |
| [City of Overland Park](https://www.opkansas.gov/events) | Farmstead, Arboretum and community centers, with times | Current listings observed; no feed found | New HTML parser |
| [Lee's Summit Parks](https://cityofls.net/parks/events) | Camps, clinics, skating | Current listings observed; no feed found | New HTML parser |
| [TeenTix KC](https://www.teentix.org/kc/calendar/events/) | Theater, music and museum dates across many venues, with times | Eight events for January 30, 2027; no feed found | New HTML parser |
| [Mid-Continent Public Library](https://www.mymcpl.org/programs/all-programs) | Largest gap: suburban Missouri branches | Its robots rules refused the audit's reader | Check the collector's own robots permission first |
| [Olathe Public Library](https://olathelibrary.librarycalendar.com/events/upcoming) | Southern Johnson County | Stored copy only; current pages refused by robots rules | Same |

Checked and not worth adding now: the National WWI Museum page showed two events, both in late 2027; the Museum of Kansas City feed was empty.

## Probe results, December 28

| Source | Events | Dates | Finding |
| --- | --- | --- | --- |
| Johnson County Library | 992, up from 500 | to May 13 | All 10 pages read. Only 29 events fall in the next 21 days, so the library's own early January is quiet. |
| KC Parent | 600, at the page cap | to February 24 | 246 in the next 21 days. Every time was an hour late: all-day events began at 1:00 AM, and Holiday Lights on Farmstead Lane read 6 PM against the city's 5 PM. Corrected here. |
| Martin City Telegraph | 88 | to April 23 | Venue sits in the title; split out here. |
| The Community Voice | 13 | to April 7 | Nine are in Wichita; routed there. |
| Kansas City Public Library | 0 | | Redirects to `calendar.kclibrary.org`. |

The corrections were tested with fixtures shaped like the probe output, not with a second live run.

## Known limit

Visit KC's listing API has no start times. Its detail pages do ("@10:00am" on Holiday Reflections). Reading them would add up to about 250 requests a day, so it needs a cap, caching and a live test.
