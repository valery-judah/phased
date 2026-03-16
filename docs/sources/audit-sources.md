# Audit sources: the standards and guides on audit evidence

Where auditors' own rules on evidence, assertions, analytical procedures, documentation and findings are written, and which part of each to read.

The PDFs are in `var/standards/` in this repository, kept out of Git (`/var/` in `.gitignore`): they are copyrighted and not ours to publish. Downloaded on 6 November 2025 from the standard setters' own sites. Some sites refuse automated downloads; those are listed under "To save by hand". The definitions quoted below were checked in the PDFs; the rest of each document has not been read. Paid standards, practice guides and books are under "Paid, with links": none is bought, so what they say about each is from the publisher's or a reviewer's description, not from reading them.

## Where to start

1. **ISA 500, paragraphs 5 to 9:** what audit evidence is, sufficient and appropriate, and what to do with information the company produced.
2. **ISA 315, paragraph A190:** the assertions a claim about transactions is about.
3. **ISA 520, paragraphs 5 to 7:** an expectation first, then the comparison, then the investigation.
4. **ISA 230, paragraphs 5 to 8:** documentation an experienced outsider can follow.
5. **The International Framework for Assurance Engagements, paragraph 26:** the five elements of any assurance engagement.
6. **The 2025 exposure draft of ISA 500:** where the definition of evidence is going.
7. **The FRC's guidance on generative and agentic AI:** what a regulator expects of an AI tool's output.

## Learning the vocabulary

What to read to model auditors' work correctly, not to become an auditor: the words and the reasoning behind significant classes of transactions, ROMMs, journal entries, controls, evidence and follow-up questions.

1. **[Introduction to Financial Accounting](https://www.coursera.org/learn/wharton-accounting/)** (Wharton, Coursera), the whole course: debits and credits, the balance sheet and the income statement, accruals, payables and receivables, depreciation, and how a transaction reaches the statements.
2. **[Auditing I: Conceptual Foundations of Auditing](https://www.coursera.org/learn/auditing-part1-conceptual-foundations)** (Illinois, Coursera), modules 3 and 5 to 8: risk and materiality, the audit of the statements, assertions, responsibilities, skepticism and quality.
3. **[Auditing II: The Practice of Auditing](https://www.coursera.org/learn/auditing-part2-the-practice)**, modules 1 to 4, 7 and 8: business processes, evidence, internal control, fraud risk, evaluating results. Sampling (modules 5 and 6) can wait.
4. **Arens et al.** as the reference book, by chapter, not cover to cover. The 16th edition in `var/` is the one [[docs/product/assurance-framing|the assurance framing]] cites; its chapter numbers differ from the 18th's, where audit objectives through audit strategy are chapters 9 to 16.
5. **The PCAOB standards,** once the words make sense, in this order: AS 2110 (identifying and assessing risks), AS 2105 (materiality), AS 1105 (audit evidence, which counts contradicting information as evidence too), AS 2201 (internal control over financial reporting), AS 2301 (responses to risk), AS 2401 (fraud, and testing journal entries against management override), AS 2810 (evaluating results), AS 1215 (documentation).
6. **COSO's Internal Control -- Integrated Framework (2013),** the executive material: what a control is, and the five components.

Standards change with the audit period: amendments to AS 2110, AS 2201 and AS 1215 take effect on 15 December 2025. A rule encoded from a standard should carry the period it applies to.

## Downloaded, in var/standards/
### The standards (IAASB)

The IAASB (International Auditing and Assurance Standards Board) sets the ISAs, which most countries outside the US adopt, and the ISAEs for other assurance work. Its 2025 Handbook comes in five volumes ([the Handbook page](https://www.iaasb.org/publications/2025-handbook-international-quality-management-auditing-review-other-assurance-and-related-services)); three are here.

| File | What it is | Read for |
|---|---|---|
| `iaasb-2025-handbook-vol1-isas.pdf` (7.4 MB) | Volume 1: the Glossary, the ISAs, the ISQMs and the practice notes | See below |
| `iaasb-2025-handbook-vol4-isaes.pdf` (2.6 MB) | Volume 4: the ISAEs, including ISAE 3000 (Revised) for assurance other than audits | Suitable criteria: relevance, completeness, reliability, neutrality, understandability |
| `iaasb-2025-handbook-vol5-frameworks.pdf` (1.3 MB) | Volume 5: the International Framework for Assurance Engagements, and the Framework for Audit Quality | Paragraph 26, the elements of an assurance engagement: a three-party relationship, an underlying subject matter, suitable criteria, sufficient appropriate evidence, and an assurance report |

In Volume 1:

- **ISA 200, paragraph 13:** the ISAs' basic definitions, among them audit evidence and professional skepticism, "an attitude that includes a questioning mind".
- **ISA 230, paragraphs 5 to 8:** audit documentation is "the record of audit procedures performed, relevant audit evidence obtained, and conclusions the auditor reached" (6(a)). Paragraph 8 asks for documentation that lets an experienced auditor with no previous connection to the audit understand what was done, the evidence and the conclusions; 6(c) defines that auditor.
- **ISA 315 (Revised 2019), paragraphs 12(a) and A189 to A190:** assertions, and their categories. For transactions: occurrence, completeness, accuracy, cut-off, classification, presentation.
- **ISA 500, paragraph 5:** audit evidence is "information used by the auditor in arriving at the conclusions on which the auditor's opinion is based". Appropriateness is "the measure of the quality of audit evidence; that is, its relevance and its reliability"; sufficiency is its quantity, and depends on risk and on quality.
- **ISA 500, paragraph 9:** information produced by the entity is used only after evaluating whether it is reliable enough, including evidence about its accuracy and completeness and whether it is precise and detailed enough. The views and lines of our cases are this kind of information: the population under audit, which is no audit evidence on its own.
- **ISA 520, paragraph 5:** substantive analytical procedures: suitable for the assertion, data reliable enough, an expectation precise enough to show a misstatement, and a difference that is acceptable without further investigation, decided beforehand.
- **ISA 520, paragraph 7:** fluctuations or relationships inconsistent with other information, or far from what was expected, are investigated: management is asked, and its answers need evidence of their own.

### Where the standards are going (IAASB, 2025)

Exposure drafts, published in August 2025 for comment until 15 December 2025; not in force ([the project page](https://www.iaasb.org/publications/proposed-revisions-audit-evidence-risk-response-isa-330-isa-500-isa-520)).

| File | What it is | Read for |
|---|---|---|
| `iaasb-2025-ed-isa500-audit-evidence.pdf` (0.9 MB) | Proposed ISA 500 (Revised), Audit Evidence | A new definition, "information, after applying audit procedures, that the auditor uses to draw conclusions", and five attributes of reliability: accuracy, completeness, authenticity, absence of bias and credibility |
| `iaasb-2025-ed-isa520-analytical-procedures.pdf` (0.6 MB) | Proposed ISA 520 (Revised), Analytical Procedures | Analytical procedures with technological tools, for example over entire populations, the way the helper reads the views |
| `iaasb-2025-ed-audit-evidence-overall.pdf` (1.4 MB) | ED-AE&RR, the exposure draft for the whole project, beside ED-330, ED-500 and ED-520 | What the project changes across the standards, and what happened to the 2022 draft of ISA 500 |

### Regulators on technology and AI

| File | What it is | Read for |
|---|---|---|
| `iaasb-2024-technology-position.pdf` (0.8 MB) | The IAASB's Technology Position, 2024 | The eight actions the IAASB takes on technology in standards |
| `iaasb-2025-technology-catalog-of-issues.pdf` (0.4 MB) | The IAASB's Technology Catalog of Issues and Possible Actions | Issues the IAASB has listed, standard by standard. The file is in an April 2025 folder but is marked Version 1.0, May 2025 |
| `pcaob-2024-genai-spotlight.pdf` (0.4 MB) | PCAOB staff Spotlight on generative AI in audits, July 2024 | What firms do with generative AI, and how some record the source data a tool used. Staff views, not rules |
| `pcaob-2024-007-technology-assisted-analysis.pdf` (1.5 MB) | PCAOB Release 2024-007, amendments to AS 1105 and AS 2301 | Auditor responsibilities when audit procedures analyse electronic information with technology; in force for fiscal years beginning on or after 15 December 2025 |
| `frc-2025-generative-agentic-ai-guidance.pdf` (0.6 MB) | UK FRC, Generative and Agentic AI Guidance, March 2025 | Three risks: deficient output, misuse of an output that is itself appropriate, and a methodology that lets a tool be used in ways that fail the standards |

## To save by hand

Free, but not downloaded: the first sites refuse automated downloads, and the last two were found afterwards. A browser can save them into `var/standards/`.

- **PCAOB auditing standards**, for audits of US public companies, as web pages:
  - [AS 1105, Audit Evidence](https://pcaobus.org/oversight/standards/auditing-standards/details/AS1105): sufficient appropriate evidence, and company-produced information.
  - [AS 1215, Audit Documentation](https://pcaobus.org/oversight/standards/auditing-standards/details/AS1215): the experienced-auditor test, as in ISA 230.
  - [AS 2110, Identifying and Assessing Risks of Material Misstatement](https://pcaobus.org/oversight/standards/auditing-standards/details/AS2110): significant accounts, relevant assertions, and understanding how significant classes of transactions are initiated, processed and recorded. The closest standard to what the helper prepares: the understanding of the streams that post to one account.
  - [AS 2305, Substantive Analytical Procedures](https://pcaobus.org/oversight/standards/auditing-standards/details/AS2305): the PCAOB's counterpart to ISA 520.
- **GAO, Government Auditing Standards, 2024 revision** (the Yellow Book, [GAO-24-106786](https://www.gao.gov/products/gao-24-106786)): the elements of a finding, criteria, condition, cause and effect; also in its [online glossary](https://gaoinnovations.gov/yellowbook/glossary.html).
- **IIA, Global Internal Audit Standards** (2024, in force from 9 January 2025), from [theiia.org](https://www.theiia.org/en/standards): Principle 14, Conduct Engagement Work, with 14.2 on analysis and potential findings and 14.3 on evaluating findings. The IIA's [bookstore](https://www.theiia.org/en/products/bookstore/global-internal-audit-standards-2024-edition/) sells the 2024 edition as a PDF and an eBook, and the translations are free PDFs; whether the English PDF needs a sign-in is still not checked.
- **IFAC, Guide to Using ISAs in the Audits of Small- and Medium-Sized Entities**, 4th edition, 2018, two volumes, free PDFs from [ifac.org](https://www.ifac.org/knowledge-gateway/audit-assurance/publications/guide-using-international-standards-auditing-audits-small-and-medium-sized-entities): the ISAs walked through in order, the second volume with a worked case. Non-authoritative, and older than ISA 315 (Revised 2019) and ISA 540 (Revised).
- **ACRA (Singapore), [Audit Practice Guidance No. 1 of 2025: Using Artificial Intelligence Responsibly](https://www.acra.gov.sg/news-events/news-announcements/audit-practice-guidance-no-1-of-2025-using-artificial-intelligence-responsibly/):** a regulator's guidance on auditors' AI tools, beside the FRC's. Not read.

## Paid, with links

Prices are as listed on 6 November 2025, for orientation. The AICPA's standards are for audits of US private companies; they are here because their wording is close to the ISAs' and their guides are the most practical.

### Standards

- **AICPA Professional Standards** ([print, $279 to $335](https://www.aicpa-cima.com/cpe-learning/publication/aicpa-professional-standards), or an online subscription from the same page): the AU-C sections, the US private-company counterparts of the ISAs. AU-C 500, as revised by SAS No. 142 (in force for periods ending on or after 15 December 2022), already judges information by its relevance and its reliability, and reliability by four attributes: accuracy, completeness, authenticity, and susceptibility to management bias. The 2025 draft of ISA 500 has five that are close to these. Also in Deloitte's [DART](https://dart.deloitte.com/USDART/home/help/dart-help-1/welcome-deloitte-accounting-research-tool-dart), as premium content with a 30-day trial.
- **ISO 19011:2025, Guidelines for auditing management systems** ([iso.org](https://www.iso.org/standard/19011)), 4th edition, May 2025: auditing outside finance, with the same three words defined plainly. Audit evidence is records, statements of fact or other information relevant to the audit criteria and verifiable; audit findings are the results of evaluating the evidence against the criteria. The definitions were read in secondary sources quoting the 2018 edition.
- **ISO/IEC 42006:2025** ([iso.org](https://www.iso.org/standard/42006), CHF 159): requirements for bodies that audit and certify AI management systems against ISO/IEC 42001. About auditing how an organisation manages AI, not an AI's output; listed so it is not mistaken for that.

### Practice guides

- **AICPA, Audit Guide: Analytical Procedures** ([2025 edition](https://www.aicpa-cima.com/cpe-learning/publication/analytical-procedures-audit-guide), revised for SAS No. 142): expectations, precision and investigating differences, as practice. ISA 520 at working level.
- **AICPA, Guide to Audit Data Analytics** ([2025 edition](https://www.aicpa-cima.com/cpe-learning/publication/guide-to-audit-data-analytics), e-book $119, $99 for members): analytics over whole populations, audit area by audit area, with an appendix on assessing whether the data are reliable. The closest guide to what the helper does with the views.
- **AICPA, Audit Guide: Risk Assessment in a Financial Statement Audit** (listed on [DART](https://dart.deloitte.com/USDART/home/auditing/aicpa/audit-accounting-guides-audit-risk-alerts/aicpa-audit-guide-risk-assessment-in), premium): significant classes of transactions, relevant assertions and how a class is processed, with practice aids. It follows *Assessing and Responding to Audit Risk in a Financial Statement Audit*, last edition 2016, now out of print. The current edition was not checked.
- **AICPA, Artificial Intelligence (AI) Considerations for Financial Statement Auditors**, October 2025, a non-authoritative practice aid for members ([the AICPA's article](https://www.aicpa-cima.com/resources/article/explore-new-aicpa-guidance-on-artificial-intelligence-ai-and-the-financial-statement-audit), [Journal of Accountancy](https://www.journalofaccountancy.com/news/2025/oct/ai-and-the-audit-aicpa-publishes-practice-aid-to-assist-auditors.html)). Its second part is about a firm's own AI tools: quality management, the team's competence, and planning how a tool is used on an engagement. The guidance closest to this product.
- **Thomson Reuters, PPC audit guides** ([the series](https://tax.thomsonreuters.com/en/accounting-solutions/c/ppc-audit-guides), for example [PPC's Guide to Audits of Nonpublic Companies](https://store.tax.thomsonreuters.com/accounting/Audit-and-Accounting/PPCs-Guide-to-Audits-of-Nonpublic-Companies/p/100200074)): audit programs and practice aids as Word and Excel workpapers. What a practising auditor's workpapers look like, field by field.
- **Joanne M. Flood, Wiley Practitioner's Guide to GAAS**, a new edition each year, the latest found [2023](https://vitalsource.com/in/products/wiley-practitioner-39-s-guide-to-gaas-2023-joanne-m-flood-v9781394152728): each AU-C section explained, with its requirements and their reasons.
- **Bumgarner and Vasarhelyi, Audit Analytics and Continuous Audit: Looking Toward the Future**, AICPA, 2015 ([AICPA download](https://aicpa-cima.com/resources/download/audit-analytics-and-continuous-audit-looking-toward-the-future), with a free account): essays on analytics and continuous assurance, from Rutgers' accounting research centre.

### Textbooks

- **Arens, Elder, Beasley and Hogan, Auditing and Assurance Services**, [18th edition](https://www.pearson.com/en-us/subject-catalog/p/auditing-and-assurance-services/P200000010148/9780138099251), Pearson, 2023: the current edition of the one in `var/`, with today's US standards and data analysis. The 16th edition (2017) was read for [[docs/product/assurance-framing|the assurance framing]], from a Markdown conversion kept outside the repository.
- **Louwers, Bagley, Blay, Strawser and Thibodeau, Auditing & Assurance Services**, [9th edition](https://www.mheducation.com/highered/product/auditing-and-assurance-services-louwers.html), McGraw Hill, 2023: a US textbook built around cases.
- **Zehms, Gramling and Rittenberg, Auditing: A Risk-Based Approach**, [12th edition](https://cengage.com/c/new-edition/9780357721872), Cengage (earlier editions under Johnstone, Gramling and Rittenberg): risk first, then the evidence that answers it, with audit evidence updated in this edition.
- **Messier, Glover and Prawitt, Auditing & Assurance Services: A Systematic Approach**, [12th edition](https://mheducation.com/highered/product/Auditing-and-Assurance-Services-A-Systematic-Approach-Messier), McGraw Hill, 2022, now sold as yearly releases (a 2025 Release; a newer listing, ISBN 978-1-266-73386-4, adds Brant Christensen as an author and gives no edition number): US standards. Its order is the reason to read it: audit risk, materiality and evidence come first, and planning, control risk and detection risk are built on them, so evidence is a foundation, not a late chapter.
- **Eilifsen, Messier, Glover and Prawitt, Auditing and Assurance Services**, [3rd international edition](https://highered.mheducation.com/sites/0077143019/information_center_view0), McGraw-Hill, 2014: the same systematic approach, written for the ISAs.
- **Hayes, Wallage and Gortemaker, Principles of Auditing: An Introduction to International Standards on Auditing**, 3rd edition, Pearson, 2014 (ISBN 978-0-273-76817-3): one chapter per area, each tied to its ISAs.
- **Porter, Simon and Hatherly, Principles of External Auditing**, [4th edition](https://blackwells.co.uk/bookshop/product/Principles-of-External-Auditing-by-Brenda-Porter-Jon-B-Simon-David-J-Hatherly/9780470974452), Wiley, 2014: UK and ISAs, with more than most on why audits exist and what they can claim.
- **Gray, Manson and Crawford, The Audit Process: Principles, Practice and Cases**, 8th edition, Cengage (ebook ISBN 978-1-4737-9222-7): UK, written to make the reader question each step.
- **O'Reilly, McDonnell and others, Montgomery's Auditing**, [12th edition](https://gov.wiley.com/WileyCDA/WileyTitle/productCd-0471346055.html), Wiley, 1998-1999: written at Coopers & Lybrand, one of the firms that became PwC; how a large firm set out evidence and assertions before today's risk standards. Out of date on the standards themselves.
- **Sawyer's Internal Auditing: Enhancing and Protecting Organizational Value**, [7th edition](https://www.theiia.org/en/products/bookstore/sawyers-internal-auditing-enhancing-and-protecting-organizational-value-7th-edition/), Internal Audit Foundation, 2019, eBook $249.99: internal audit's engagement work and findings, at length.

### Where auditors' first principles come from

Auditing has its own theory, older than the standards, whose first principles are accountability, verifiability, and evidence weighed against criteria.

- **Mautz and Sharaf, The Philosophy of Auditing**, American Accounting Association, Monograph No. 6, 1961 ([AAA](https://aaahq.org/node/39944)): the first attempt at a theory of auditing, as postulates and concepts: evidence, due care, fair presentation, independence. Its first postulate is that financial statements and financial data are verifiable.
- **AAA Committee on Basic Auditing Concepts, A Statement of Basic Auditing Concepts**, Studies in Accounting Research No. 6, 1973, 58 pages, out of print (in libraries, for example [Texas A&M](https://libcat.library.tamu.edu/Record/in00002248712)): the definition of auditing still quoted in textbooks, a systematic process of obtaining and evaluating evidence about assertions to ascertain how far they correspond to established criteria, and reporting the result. What it means for a statement to rest on evidence, in one sentence.
- **David Flint, Philosophy and Principles of Auditing: An Introduction**, Macmillan, 1988 ([library record](https://ci.nii.ac.jp/ncid/BA0379455X?l=en)): postulates that begin from a relationship of accountability, then authority, process (evidence, reporting, materiality) and standards.
- **Yoshihide Toba, "A General Theory of Evidence as the Conceptual Foundation in Auditing Theory"**, *The Accounting Review*, January 1975, pages 7 to 24 (JSTOR or a university library): a theory of audit evidence itself.
- **Michael Power, The Audit Society: Rituals of Verification**, [Oxford University Press](https://blackwells.co.uk/bookshop/product/9780198289470), 1997, paperback 1999: the critique. Audits can come to verify that checking was done rather than what is true. The same risk as code checks that hold by construction while the statement is still wrong.

### Evidence and argument, outside auditing

- **Stephen Toulmin, The Uses of Argument**, updated edition, Cambridge University Press, 2003, first 1958 (ISBN 978-0-521-53483-3, [WorldCat](https://search.worldcat.org/title/The-uses-of-argument/oclc/57253830)): claim, data, warrant, backing, qualifier and rebuttal: the parts of an argument and of what it rests on.
- **Anderson, Schum and Twining, Analysis of Evidence**, 2nd edition, Cambridge University Press, 2005 (ISBN 978-0-521-67316-7): evidence in law, with the chart method, a drawing of what each claim rests on and what weighs against it.

## Guides

Study and practice articles, read on 6 November 2025; useful for the vocabulary, not authoritative.

- **ACCA, [Audit evidence: when is enough enough?](https://accaglobal.com/uk/en/technical-activities/uk-tech/in-practice/2024/April/Audit-evidence-when-is-enough-enough.html):** sufficiency against appropriateness, and why more poor evidence does not help.
- **ACCA, [Assertions](https://www.accaglobal.com/gb/en/student/exam-support-resources/fundamentals-exams-study-resources/f8/technical-articles/assertions.html):** each assertion, and which direction of test bears on it.
- **ACCA, [Analytical procedures](https://www.accaglobal.com/uk/en/student/exam-support-resources/professional-exams-study-resources/p7/technical-articles/analytical-procedures.html):** expectations, precision and investigation in practice.
- **Fieldguide, [Audit tie-out procedures](https://www.fieldguide.io/resource-articles/audit-tie-out-procedures), and AccountingTools, [Audit tick marks](https://accountingtools.com/articles/what-are-audit-tick-marks.html):** tracing each figure to its workpaper, and marking what was checked.

## Already in var/

- `arens_a_elder_r_beasley_m_auditing_and_assurance_services.pdf`: Arens, Elder and Beasley, *Auditing and Assurance Services*, 14th edition (Pearson, 2012), 889 pages. A textbook on the whole audit: evidence, assertions, analytical procedures and working papers, with US standards of its time.
- `arens_16.pdf`: the 16th edition (Pearson, 2017), the one [[docs/product/assurance-framing|the assurance framing]] is built on.
- `arens-16/`: a link to the 16th edition converted to Markdown, one file per chapter, kept outside the repository. [[docs/product/assurance-framing|The assurance framing]], [[docs/domain/domain|the domain]] and the notes in `docs/sources/` link into it.
- `messier_auditing_and_assurance_services_a_system.pdf`: Messier, Glover and Prawitt, *Auditing & Assurance Services: A Systematic Approach*; its edition is not checked, and it is not read yet.
