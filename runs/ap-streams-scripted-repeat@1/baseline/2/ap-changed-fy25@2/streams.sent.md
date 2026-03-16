<population.scope>
{
  "entity": "Northstar Retail Ltd",
  "account": "Accounts payable",
  "current_period": "FY25",
  "prior_period": "FY24",
  "currency": "GBP",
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
        "unit": "GBP",
        "measure": "amount",
        "period": "FY25"
      },
      {
        "name": "amount_fy24",
        "kind": "amount",
        "unit": "GBP",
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
        "CD-BATCH",
        1320000,
        960000,
        12,
        12
      ],
      [
        "INS-VOUCHER",
        300000,
        300000,
        1,
        1
      ],
      [
        "ACQ-POST",
        1200000,
        500000,
        3,
        2
      ],
      [
        "EDI-FREIGHT",
        900000,
        null,
        2,
        null
      ],
      [
        "DM-REBATE",
        null,
        680000,
        null,
        1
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
        "unit": "GBP",
        "measure": "amount",
        "period": "FY25"
      },
      {
        "name": "amount_fy24",
        "kind": "amount",
        "unit": "GBP",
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
        "SYS_PAY",
        2220000,
        960000,
        14,
        12
      ],
      [
        "M.PATEL",
        1500000,
        800000,
        4,
        3
      ],
      [
        "L.GOMEZ",
        null,
        680000,
        null,
        1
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
        "unit": "GBP",
        "measure": "amount",
        "period": "FY25"
      },
      {
        "name": "amount_fy24",
        "kind": "amount",
        "unit": "GBP",
        "measure": "amount",
        "period": "FY24"
      }
    ],
    "rows": [
      [
        "Cash in bank",
        1320000,
        960000
      ],
      [
        "Prepaid insurance",
        300000,
        300000
      ],
      [
        "Inventory",
        1200000,
        500000
      ],
      [
        "Freight and distribution expense",
        900000,
        null
      ],
      [
        "Purchase returns and allowances",
        null,
        680000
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
        "unit": "GBP",
        "measure": "amount",
        "period": "FY25"
      },
      {
        "name": "amount_fy24",
        "kind": "amount",
        "unit": "GBP",
        "measure": "amount",
        "period": "FY24"
      }
    ],
    "rows": [
      [
        "Jan",
        410000,
        380000
      ],
      [
        "Feb",
        510000,
        80000
      ],
      [
        "Mar",
        110000,
        330000
      ],
      [
        "Apr",
        110000,
        80000
      ],
      [
        "May",
        560000,
        80000
      ],
      [
        "Jun",
        510000,
        80000
      ],
      [
        "Jul",
        110000,
        80000
      ],
      [
        "Aug",
        110000,
        80000
      ],
      [
        "Sep",
        110000,
        330000
      ],
      [
        "Oct",
        510000,
        80000
      ],
      [
        "Nov",
        560000,
        80000
      ],
      [
        "Dec",
        110000,
        760000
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
        "unit": "GBP",
        "measure": "amount",
        "period": "FY25"
      },
      {
        "name": "amount_fy24",
        "kind": "amount",
        "unit": "GBP",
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
        1320000,
        960000,
        12,
        12
      ],
      [
        "P2",
        "Dr Prepaid insurance / Cr Accounts payable",
        300000,
        300000,
        1,
        1
      ],
      [
        "P3",
        "Dr Inventory / Cr Accounts payable",
        1200000,
        500000,
        3,
        2
      ],
      [
        "P4",
        "Dr Freight and distribution expense / Cr Accounts payable",
        900000,
        null,
        2,
        null
      ],
      [
        "P5",
        "Dr Accounts payable / Cr Purchase returns and allowances",
        null,
        680000,
        null,
        1
      ]
    ]
  }
}
</population.views>
