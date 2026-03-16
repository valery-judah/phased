## Streams

| stream | source | preparer | other_side_account | posting_pattern | months_fy25 | months_fy24 | amount_fy25 | amount_fy24 | entries_fy25 | entries_fy24 | status | linked_by |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 | CD-JOURNAL | SYS_AP | Cash in bank | P1 | all | all | 1,200,000 | 1,200,000 | 12 | 12 | recurring | CD-JOURNAL matches Cash in bank and P1 on 1,200,000 and 12 entries in both periods; SYS_AP in FY24 matches CD-JOURNAL alone on 1,200,000 and 12 entries, and all twelve months of trend hold at least 100,000 on the assumption that the 12 entries are equal. |
| S2 | ACQ-JOURNAL | J.MILLER | Inventory | P2 | Apr, Oct | Apr, Oct | 1,000,000 | 1,000,000 | 2 | 2 | recurring | ACQ-JOURNAL matches J.MILLER, Inventory and P2 on 1,000,000 and 2 entries in both periods; Apr and Oct hold 600,000 in both periods against 100,000 in baseline months on the assumption of equal entries. |
| S3 | EDI-INVOICE | SYS_AP | Equipment | P3 | Dec | none | 3,000,000 | none | 1 | none | started | EDI-INVOICE matches Equipment and P3 on 3,000,000 and 1 entry in FY25; SYS_AP holds 4,200,000 across 13 entries in FY25, matching CD-JOURNAL and EDI-INVOICE together, and Dec holds 3,100,000 in FY25 against 100,000 in FY24. |
| S4 | DM-JOURNAL | R.SINGH | Purchase returns and allowances | P4 | none | Mar, Sep | none | 600,000 | none | 2 | stopped | DM-JOURNAL matches R.SINGH, Purchase returns and allowances and P4 on 600,000 and 2 entries in FY24; Mar and Sep hold 400,000 in FY24 against 100,000 in FY25 on the assumption of equal entries. |

## Questions for the client

- S3: Does the FY25 EDI-INVOICE posting of 3,000,000 against Equipment represent a new supplier EDI feed, and was the equipment received on or before year end so the obligation belongs in FY25 Accounts payable?
- S4: Why were there no DM-JOURNAL postings against Purchase returns and allowances in FY25 after 600,000 across 2 entries in FY24—were there no vendor returns or are debit memos now recorded through another source?
