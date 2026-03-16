<population.scope>
{
  "entity": "Entity A",
  "account": "Accounts payable",
  "current_period": "FY25",
  "prior_period": "FY24",
  "currency": "USD",
  "notes": [
    "Amounts are gross activity: the sum of absolute debit and credit postings to the account."
  ]
}
</population.scope>

<population.views>
{
  "sources": {
    "description": "Gross activity by journal source.",
    "grain": "one journal source: the journal, subledger interface or batch that posted the entries",
    "dimension": "source",
    "columns": [
      {
        "name": "source",
        "kind": "identifier"
      },
      {
        "name": "amount_fy25",
        "kind": "amount",
        "unit": "USD",
        "measure": "amount",
        "period": "FY25"
      },
      {
        "name": "amount_fy24",
        "kind": "amount",
        "unit": "USD",
        "measure": "amount",
        "period": "FY24"
      },
      {
        "name": "entries_fy25",
        "kind": "count",
        "measure": "entries",
        "period": "FY25"
      },
      {
        "name": "entries_fy24",
        "kind": "count",
        "measure": "entries",
        "period": "FY24"
      }
    ],
    "rows": [
      [
        "CD-JOURNAL",
        1200000,
        1200000,
        12,
        12
      ],
      [
        "ACQ-JOURNAL",
        1000000,
        1000000,
        2,
        2
      ],
      [
        "MANUAL-JE",
        1210000,
        630000,
        3,
        2
      ]
    ]
  },
  "posting_users": {
    "description": "Gross activity by posting user.",
    "grain": "one posting user: the user account the entries were posted under, a person or a system account",
    "dimension": "posting_user",
    "columns": [
      {
        "name": "posting_user",
        "kind": "identifier"
      },
      {
        "name": "amount_fy25",
        "kind": "amount",
        "unit": "USD",
        "measure": "amount",
        "period": "FY25"
      },
      {
        "name": "amount_fy24",
        "kind": "amount",
        "unit": "USD",
        "measure": "amount",
        "period": "FY24"
      },
      {
        "name": "entries_fy25",
        "kind": "count",
        "measure": "entries",
        "period": "FY25"
      },
      {
        "name": "entries_fy24",
        "kind": "count",
        "measure": "entries",
        "period": "FY24"
      }
    ],
    "rows": [
      [
        "SYS_AP",
        1200000,
        1200000,
        12,
        12
      ],
      [
        "J.MILLER",
        1000000,
        1000000,
        2,
        2
      ],
      [
        "A.CHEN",
        1210000,
        630000,
        3,
        2
      ]
    ]
  },
  "osje": {
    "description": "Other side of journal entry: gross activity by the account on the other side of postings to Accounts payable.",
    "grain": "one account on the other side of the postings",
    "dimension": "other_side_account",
    "columns": [
      {
        "name": "other_side_account",
        "kind": "identifier"
      },
      {
        "name": "amount_fy25",
        "kind": "amount",
        "unit": "USD",
        "measure": "amount",
        "period": "FY25"
      },
      {
        "name": "amount_fy24",
        "kind": "amount",
        "unit": "USD",
        "measure": "amount",
        "period": "FY24"
      }
    ],
    "rows": [
      [
        "Cash in bank",
        1200000,
        1200000
      ],
      [
        "Equipment",
        1000000,
        1000000
      ],
      [
        "Repairs and maintenance",
        870000,
        630000
      ],
      [
        "Notes payable",
        340000,
        null
      ]
    ]
  },
  "trend": {
    "description": "Gross activity by calendar month.",
    "grain": "one calendar month",
    "dimension": "month",
    "columns": [
      {
        "name": "month",
        "kind": "period"
      },
      {
        "name": "amount_fy25",
        "kind": "amount",
        "unit": "USD",
        "measure": "amount",
        "period": "FY25"
      },
      {
        "name": "amount_fy24",
        "kind": "amount",
        "unit": "USD",
        "measure": "amount",
        "period": "FY24"
      }
    ],
    "rows": [
      [
        "Jan",
        320000,
        320000
      ],
      [
        "Feb",
        100000,
        100000
      ],
      [
        "Mar",
        100000,
        100000
      ],
      [
        "Apr",
        600000,
        600000
      ],
      [
        "May",
        100000,
        100000
      ],
      [
        "Jun",
        100000,
        100000
      ],
      [
        "Jul",
        100000,
        100000
      ],
      [
        "Aug",
        100000,
        100000
      ],
      [
        "Sep",
        440000,
        100000
      ],
      [
        "Oct",
        600000,
        600000
      ],
      [
        "Nov",
        100000,
        100000
      ],
      [
        "Dec",
        750000,
        510000
      ]
    ]
  },
  "posting_patterns": {
    "description": "Posting patterns: groups of entries that debit and credit the same GL accounts. A posting pattern does not record source, posting user or date.",
    "grain": "one posting pattern",
    "dimension": "posting_pattern",
    "columns": [
      {
        "name": "posting_pattern",
        "kind": "identifier"
      },
      {
        "name": "accounts",
        "kind": "text"
      },
      {
        "name": "amount_fy25",
        "kind": "amount",
        "unit": "USD",
        "measure": "amount",
        "period": "FY25"
      },
      {
        "name": "amount_fy24",
        "kind": "amount",
        "unit": "USD",
        "measure": "amount",
        "period": "FY24"
      },
      {
        "name": "entries_fy25",
        "kind": "count",
        "measure": "entries",
        "period": "FY25"
      },
      {
        "name": "entries_fy24",
        "kind": "count",
        "measure": "entries",
        "period": "FY24"
      }
    ],
    "rows": [
      [
        "P1",
        "Dr Accounts payable / Cr Cash in bank",
        1200000,
        1200000,
        12,
        12
      ],
      [
        "P2",
        "Dr Equipment / Cr Accounts payable",
        1000000,
        1000000,
        2,
        2
      ],
      [
        "P3",
        "Dr Repairs and maintenance / Cr Accounts payable",
        650000,
        410000,
        1,
        1
      ],
      [
        "P4",
        "Dr Accounts payable / Cr Repairs and maintenance",
        220000,
        220000,
        1,
        1
      ],
      [
        "P5",
        "Dr Accounts payable / Cr Notes payable",
        340000,
        null,
        1,
        null
      ]
    ]
  }
}
</population.views>
