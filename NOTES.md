INTERVIEW
- Who is the end user? What are their goals? What is their typical day like? What is success for them?
- Who is buying the software? What are their goals? What is success for them?
- 

PIPELINE
- Extract & Classify ?
- Classify - What kind of information is it?
- Normalize - Does it need to be converted to a standard format (e.g. addresses or 1000000 vs one million vs 1M).
- Categories / Taxonomy / Names - Does it need to be verified against a canonical list or taxonomy
- 




ACTIONS
- Once I get the JSON files, run /explore-data on them in Claude Code so I can better understand what's in there

- Classify type of documents difference
    - deterministic (e.g. dates, policy numbers, arithmetic)
    - normalize (e.g. should I have an LLM clean things up for easier comparison?)
    - compare to "Golden Record" e.g. company names might have a declarative list of choices
    - identify sections of a document (e.g. coverage is a check in the record, which parts of the new document cover this)
    - pure semantics / LLM judge - 

SYSTEM ACTIONS
- Import the data
- Run tests around data extraction (maybe not?)
- Run tests against data comparison (e.g. TestCo LLC and TestCo are they the same or are they different)
    - Does each user need a canonical list?

- What does it take to run an LLM evaluation
- What does the user view look like?





POSSIBLE FEATURES






DATA
- system of record (spreadsheet, structured data)
- new document (e.g. Reducto output, unstructured)


RAW NOTES
- renewals, certificates, audits, endorsements
- what makes a discrepancy obvious vs. subtle?
- When can the system handle it on its own, and when does a human need to step in?
- What does that person actually need on their screen to make a call?





LLM Assessment: Not all discrepancies carry the same weight; these changes are operationally critical
. In these cases, the LLM should not only calculate a match confidence score but also assign a severity score (e.g., low, medium, high) to the field itself
. Even if the LLM is 100% confident that the document limits are $1M while the system of record says $2M, the high severity of a coverage reduction means it must automatically trigger a human review rather than being auto-approved


One thing I noticed in your updated NOTES.md — the severity score idea (high-severity field changes auto-route to human review regardless of LLM confidence) is a great hook to have ready. If the interview surfaces something like it, that's a 5-minute runner: add a severity_judge runner that returns {match_confidence, severity, requires_review}, then a UI route that filters runs where requires_review=true. Same pattern as everything else.
