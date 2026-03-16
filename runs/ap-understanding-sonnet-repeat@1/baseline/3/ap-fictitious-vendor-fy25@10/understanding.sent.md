<population.scope>
{
  "entity": "Calder Distribution Ltd",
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
        "ACQ-MATCH",
        17384854,
        15732822,
        601,
        560
      ],
      [
        "AP-NONPO",
        2196958,
        1839156,
        269,
        240
      ],
      [
        "CD-RUN",
        19366419,
        17375850,
        864,
        791
      ],
      [
        "DM-JOURNAL",
        129189,
        108922,
        23,
        20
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
        "K.NOVAK",
        1199176,
        923977,
        130,
        124
      ],
      [
        "SYS_MATCH",
        15214563,
        15732822,
        522,
        560
      ],
      [
        "T.BAKER",
        3297262,
        1024101,
        241,
        136
      ],
      [
        "SYS_PAY",
        19366419,
        17375850,
        864,
        791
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
        "Inventory",
        17384854,
        15732822
      ],
      [
        "Freight and distribution expense",
        278806,
        284217
      ],
      [
        "Professional fees",
        590570,
        610375
      ],
      [
        "Repairs and maintenance",
        884536,
        496880
      ],
      [
        "Utilities",
        443046,
        447684
      ],
      [
        "Cash in bank",
        19366419,
        17375850
      ],
      [
        "Purchase returns and allowances",
        129189,
        108922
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
        3523756,
        2695632
      ],
      [
        "Feb",
        2713230,
        2714265
      ],
      [
        "Mar",
        3075415,
        3035170
      ],
      [
        "Apr",
        3201510,
        2987363
      ],
      [
        "May",
        3494536,
        3015402
      ],
      [
        "Jun",
        3135875,
        2708076
      ],
      [
        "Jul",
        3380361,
        3128329
      ],
      [
        "Aug",
        3532535,
        3156266
      ],
      [
        "Sep",
        3005250,
        2677745
      ],
      [
        "Oct",
        3559395,
        3129492
      ],
      [
        "Nov",
        3219244,
        3163043
      ],
      [
        "Dec",
        3236313,
        2645967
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
        "Dr Inventory / Cr Accounts payable",
        17384854,
        15732822,
        601,
        560
      ],
      [
        "P2",
        "Dr Freight and distribution expense / Cr Accounts payable",
        278806,
        284217,
        36,
        27
      ],
      [
        "P3",
        "Dr Professional fees / Cr Accounts payable",
        590570,
        610375,
        85,
        85
      ],
      [
        "P4",
        "Dr Repairs and maintenance / Cr Accounts payable",
        884536,
        496880,
        83,
        64
      ],
      [
        "P5",
        "Dr Utilities / Cr Accounts payable",
        443046,
        447684,
        65,
        64
      ],
      [
        "P6",
        "Dr Accounts payable / Cr Cash in bank",
        19366419,
        17375850,
        864,
        791
      ],
      [
        "P7",
        "Dr Accounts payable / Cr Purchase returns and allowances",
        129189,
        108922,
        23,
        20
      ]
    ]
  },
  "source_patterns": {
    "description": "Gross activity by journal source and posting pattern, with the months each source pattern posts in.",
    "grain": "one journal source and one posting pattern that have entries together",
    "dimension": "source_pattern",
    "columns": [
      {
        "name": "source_pattern",
        "kind": "identifier"
      },
      {
        "name": "source",
        "kind": "identifier"
      },
      {
        "name": "posting_pattern",
        "kind": "identifier"
      },
      {
        "name": "months_fy25",
        "kind": "text",
        "description": "the months of FY25 it posts in: all, or the list of months"
      },
      {
        "name": "months_fy24",
        "kind": "text",
        "description": "the months of FY24 it posts in: all, or the list of months"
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
        "name": "amount_change",
        "kind": "amount",
        "description": "amount_fy25 less amount_fy24",
        "unit": "GBP"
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
        "SP1",
        "ACQ-MATCH",
        "P1",
        "all",
        "all",
        17384854,
        15732822,
        1652032,
        601,
        560
      ],
      [
        "SP2",
        "AP-NONPO",
        "P2",
        "all",
        "all",
        278806,
        284217,
        -5411,
        36,
        27
      ],
      [
        "SP3",
        "AP-NONPO",
        "P3",
        "all",
        "all",
        590570,
        610375,
        -19805,
        85,
        85
      ],
      [
        "SP4",
        "AP-NONPO",
        "P4",
        "all",
        "all",
        884536,
        496880,
        387656,
        83,
        64
      ],
      [
        "SP5",
        "AP-NONPO",
        "P5",
        "all",
        "all",
        443046,
        447684,
        -4638,
        65,
        64
      ],
      [
        "SP6",
        "CD-RUN",
        "P6",
        "all",
        "all",
        19366419,
        17375850,
        1990569,
        864,
        791
      ],
      [
        "SP7",
        "DM-JOURNAL",
        "P7",
        [
          "Jan",
          "Apr",
          "May",
          "Jun",
          "Jul",
          "Aug",
          "Sep",
          "Oct",
          "Nov",
          "Dec"
        ],
        [
          "Jan",
          "Feb",
          "Mar",
          "Apr",
          "May",
          "Jun",
          "Jul",
          "Aug",
          "Sep",
          "Oct",
          "Nov"
        ],
        129189,
        108922,
        20257,
        23,
        20
      ]
    ]
  },
  "source_users": {
    "description": "Gross activity by journal source and posting user.",
    "grain": "one journal source and one posting user that have entries together",
    "dimension": "source_user",
    "columns": [
      {
        "name": "source_user",
        "kind": "identifier"
      },
      {
        "name": "source",
        "kind": "identifier"
      },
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
        "U1",
        "ACQ-MATCH",
        "K.NOVAK",
        125591,
        null,
        3,
        null
      ],
      [
        "U2",
        "ACQ-MATCH",
        "SYS_MATCH",
        15214563,
        15732822,
        522,
        560
      ],
      [
        "U3",
        "ACQ-MATCH",
        "T.BAKER",
        2044700,
        null,
        76,
        null
      ],
      [
        "U4",
        "AP-NONPO",
        "K.NOVAK",
        1073585,
        923977,
        127,
        124
      ],
      [
        "U5",
        "AP-NONPO",
        "T.BAKER",
        1123373,
        915179,
        142,
        116
      ],
      [
        "U6",
        "CD-RUN",
        "SYS_PAY",
        19366419,
        17375850,
        864,
        791
      ],
      [
        "U7",
        "DM-JOURNAL",
        "T.BAKER",
        129189,
        108922,
        23,
        20
      ]
    ]
  }
}
</population.views>

<context>
{
  "schema": "audit-context@3",
  "objective": "Update the understanding of the flows of transactions that post to Accounts payable for FY25: which streams post to it, how each aligns with the prior-year understanding, and what to ask the client.",
  "prior_streams": [
    {
      "id": "PS1",
      "text": "Invoices for services have no purchase order and no receiving report. K.NOVAK and T.BAKER enter them through AP-NONPO to Repairs and maintenance, Utilities, Professional fees or Freight and distribution expense. Each vendor's invoices go to one of the two clerks, and the other covers absences."
    },
    {
      "id": "PS2",
      "text": "T.BAKER records a vendor's debit memo for goods returned through DM-JOURNAL to Purchase returns and allowances."
    },
    {
      "id": "PS3",
      "text": "Merchandise is bought on purchase orders. When a vendor's invoice agrees with its order and receiving report, SYS_MATCH records it through ACQ-MATCH to Inventory."
    },
    {
      "id": "PS4",
      "text": "SYS_PAY pays the vouchers that are due every Friday through CD-RUN from Cash in bank, one entry per voucher."
    }
  ],
  "controls": [
    {
      "id": "CTL1",
      "text": "A voucher without an order needs R.HALE's approval, and at 25,000 or more the budget holder's as well."
    },
    {
      "id": "CTL2",
      "text": "Only vendor master maintenance creates or changes vendors; nobody who enters vouchers does."
    }
  ],
  "users_and_roles": [
    {
      "id": "USR1",
      "text": "SYS_MATCH: automated three-way match of a vendor's invoice with its order and receiving report."
    },
    {
      "id": "USR2",
      "text": "SYS_PAY: automated weekly payment run."
    },
    {
      "id": "USR3",
      "text": "K.NOVAK: accounts payable clerk who enters vouchers that have no order."
    },
    {
      "id": "USR4",
      "text": "T.BAKER: accounts payable clerk who enters vouchers that have no order."
    },
    {
      "id": "USR5",
      "text": "S.REID: vendor master maintenance, posts nothing to the ledger."
    },
    {
      "id": "USR6",
      "text": "R.HALE: accounts payable supervisor, approves vouchers that have no order."
    }
  ],
  "analytical_expectations": [
    {
      "id": "AE1",
      "text": "Management's budget for FY25 has about 7% more merchandise orders and about 4% more service invoices than FY24, at prices like those of FY24."
    }
  ],
  "known_events": [
    {
      "id": "K1",
      "text": "A lift maintenance contract with Pennine Lift Maintenance Ltd started in March 2025. Management expects it to cost about 200,000 GBP in FY25, charged to Repairs and maintenance."
    },
    {
      "id": "K2",
      "text": "After a staff cut, K.NOVAK became the backup for vendor master maintenance on 2025-02-17 and can create vendors from that date."
    }
  ],
  "parameters": [
    {
      "name": "investigation_threshold",
      "value": 100000,
      "unit": "GBP",
      "purpose": "A change in a row of source_patterns between the periods of this amount or more needs an explanation, unless an analytical expectation or a known event covers it.",
      "approved_by": "engagement manager"
    }
  ]
}
</context>
