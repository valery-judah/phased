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
        "EDI-INVOICE",
        3000000,
        null,
        1,
        null
      ],
      [
        "DM-JOURNAL",
        null,
        600000,
        null,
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
        4200000,
        1200000,
        13,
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
        "R.SINGH",
        null,
        600000,
        null,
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
        "Inventory",
        1000000,
        1000000
      ],
      [
        "Equipment",
        3000000,
        null
      ],
      [
        "Purchase returns and allowances",
        null,
        600000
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
        100000,
        100000
      ],
      [
        "Feb",
        100000,
        100000
      ],
      [
        "Mar",
        100000,
        400000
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
        100000,
        400000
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
        3100000,
        100000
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
        "Dr Inventory / Cr Accounts payable",
        1000000,
        1000000,
        2,
        2
      ],
      [
        "P3",
        "Dr Equipment / Cr Accounts payable",
        3000000,
        null,
        1,
        null
      ],
      [
        "P4",
        "Dr Accounts payable / Cr Purchase returns and allowances",
        null,
        600000,
        null,
        2
      ]
    ]
  }
}
</population.views>
