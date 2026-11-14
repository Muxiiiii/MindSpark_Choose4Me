# MindSpark

Team name: MindSpark

## 1. Problem

When shoppers consider a discretionary purchase, choosing a product is only part of the decision. They may also wonder whether they need it, whether it adds enough value over what they already own, or whether they should wait. Whether shoppers have found one tempting product or are comparing several alternatives, they often seek advice from friends.



## 2. User

Our primary user is a shopper considering a nonessential purchase with either one product in mind or several alternatives, rather than someone replenishing everyday necessities. Examples include a student choosing an outfit for graduation, a player considering a console for particular games. Invited friends are secondary users who contribute advice without creating an account. Buyers are users who buy with the affliate links we provide if they decide to buy.

Group chats make it difficult to compare responses, distinguish personal taste from relevant advice, and retain the reasoning behind a decision


## 3. MVP

The MVP offers two separate entry points: **“Should I buy this?”** and **“Which should I choose?”** Both accept product links, with screenshots or manual entry as fallbacks, and use a short purchase brief: intended use or occasion, budget and currency, must-have requirements, relevant items already owned, and the main uncertainty. Then users can share links to friends. Friends see the product(s) and purchase brief, then give thumbs up (“I support buying this”) or thumbs down (“I do not recommend buying this now”), optionally adding a reason. “Not sure” is also available and is never counted as a negative vote.


Not in the MVP: universal category support, live price or inventory guarantees, price tracking, automatic alternative-product discovery, sponsored product discovery, affiliate attribution, merchant dashboards, stranger voting, social feeds, or a learned personal-style recommender.

## 4. Data



Evaluation uses 50 saved product pages, 30 screenshots, 150 team-labeled product records, and 40 written decision scenarios: 10 for each combination of mode (single or multiple products) and category (clothing or consoles). Scenarios include conflicting preferences, unknown specifications, ties, no friend responses, all candidates failing a requirement, and justified buy, do-not-buy-now, or insufficient-information outcomes. Negative cases include both timing concerns and poor fit, testing that explanations preserve these differences without creating separate voting categories. Synthetic comments include sarcasm, negation, conditional statements, and off-topic remarks. 


## 5. Models and APIs

- **Extraction:** Read Open Graph and schema.org Product metadata first. Use a small vision-language model for screenshots and unstructured text, returning fields in a fixed schema with source evidence. Require user confirmation of consequential fields. A price must match the selected variant, currency, and price type; appearing somewhere in a page is insufficient. Ambiguous prices remain unknown.
- **Feedback synthesis:** Use a small language model to group comments into themes while preserving disagreement and conditions. Each theme includes comment IDs and short supporting excerpts. Code verifies IDs and excerpt matches; semantic support is checked separately in evaluation. ID validation alone is not treated as protection against misrepresentation.
- **Decision support:** Code computes vote counts and applies confirmed hard constraints. The model assesses the single product or compares eligible alternatives and explains tradeoffs using only the purchase brief, sourced product facts, and feedback. Unsupported specifications or compatibility claims trigger clarification rather than completion from model memory. Personalization uses structured context; vector retrieval is not required for the MVP.
- **Cost:** Measure the complete workflow, including image processing, extraction, summaries, retries, and clarification calls. The previous $0.03 estimate is an unvalidated reference, not a committed unit cost. Report median and high-percentile API cost per decision and infrastructure costs separately.

## 6. Evaluation

The MVP evaluation focuses on whether the implemented functions work accurately and reliably. A recommendation is acceptable when it respects confirmed requirements, represents feedback accurately, explains relevant tradeoffs, and acknowledges uncertainty. There is not necessarily one objectively correct product. 



## 7. Risks

| Risk | Mitigation / fallback |
| --- | --- |
| Users have no saved history or friends do not respond. | Use the purchase brief, show a provisional assessment or comparison, and ask a focused question when necessary. Do not fabricate preferences or social consensus. |
| Retailer pages block requests or extracted fields are ambiguous. | Offer screenshot and manual entry, retain source evidence, and require confirmation of consequential fields. Saved snapshots test extraction but do not establish live-site reliability. |
| Comments are summarized inaccurately despite valid citations. | Show supporting excerpts and original comments; evaluate semantic support. If evidence checks fail, omit the synthesis and show verified counts and original feedback. |
| The model invents specifications or ignores constraints. | Use sourced facts and deterministic constraint checks. Leave unsupported facts unknown and request clarification before recommending on that basis. |

