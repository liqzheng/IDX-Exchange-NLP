# Fair Housing Advertising: Guide for the Team

This is a short guide for developers working on the compliance checker. It is not legal
advice. When in doubt, ask a compliance person or a lawyer.

## The rule
The federal Fair Housing Act (section 804(c), 42 U.S.C. 3604(c)) makes it illegal to publish a
housing ad that shows a preference, limitation, or discrimination based on a protected class.
In California, the Fair Employment and Housing Act (FEHA) adds more protected characteristics.

**Describe the property, not the people who should live there.**

## Protected classes
- Federal: race, color, religion, sex, disability, familial status (children under 18),
  national origin.
- California (FEHA) adds, among others: sexual orientation, gender identity and expression,
  marital status, ancestry, age, source of income (including Section 8 and other vouchers),
  medical condition, genetic information, and military or veteran status.

## Examples
| Not OK (error) | OK instead |
|---|---|
| adults only, no children | quiet 2 bedroom condo |
| perfect for singles / couples | cozy 1 bedroom |
| Christian community | near St. Mary's Church (landmark) |
| no wheelchairs | third-floor walk-up, no elevator |
| white neighborhood | tree-lined street, near parks |
| no Section 8 (illegal in California) | (remove) |

| Review (warning) | Why |
|---|---|
| exclusive / restricted neighborhood | can suggest some people are kept out |
| safe neighborhood | about residents, not the property; use facts like "gated entry" |
| ethnic / diverse area | describes residents |
| 55+ / senior community, "active adult community" | legal only for housing that qualifies for the senior exemption |
| bachelor pad, empty nesters | suggests a type of resident |

| Note (info) | Suggestion |
|---|---|
| master bedroom | "primary bedroom" (not a violation; many MLSs prefer it) |
| mother-in-law suite | "in-law unit" or "ADU" |
| handicap accessible | "accessible" |
| near the church | fine as a landmark |

## Context matters
No word list is official or complete. HUD's 1995 guidance (the Achtenberg memo) says words must
be read in context: "family room" and "master bedroom" describe the property and are fine. The
checker only flags text for a person to read; it does not decide.

## How the checker uses these levels
- **error**: the listing is not published until the agent edits the text.
- **warning**: a compliance person reviews it.
- **info**: published, with a suggestion for the agent.

## Sources
- HUD, Guidance Regarding Advertisements Under §804(c) of the Fair Housing Act (Jan 9, 1995):
  https://www.hud.gov/sites/documents/DOC_7784.PDF
- California Civil Rights Department, Fair Housing and Source of Income FAQ:
  https://calcivilrights.ca.gov/wp-content/uploads/sites/32/2020/02/SourceofIncomeFAQ_ENG.pdf
- C.A.R., Fair Housing Rules: What to Say or Not Say (2022)
