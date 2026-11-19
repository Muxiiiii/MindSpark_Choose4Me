# Choose4Me

Team name: MindSpark

## 1. Problem

Impulse buying nonessential items often leads to regret. Gen Z social media impulse shoppers spent $844 in the past year [1], and about half say they regret most of those purchases [2]. Assuming half of this spending is regretted, that amounts to about $420 annually. We model the loss from regretted impulse purchases as regretted spending × (share kept × value lost + share returned × return cost), assuming 50% are kept (losing 70% of their value) and returns cost 15% in fees and time. This yields about $180 in annual losses per shopper ($130–$240 under different assumptions).

Discretionary purchases go beyond picking a product. Shoppers consider whether they need an item, whether it adds value, and when to buy it, often turning to friends for advice on a potential purchase or its alternatives. Aiming to help shoppers save through smarter decisions, Choose4Me generates a concise purchase brief and helps gather feedback from friends. Research shows that waiting around 25 hours or listing pros and cons reduces impulse buying [3]. Avoiding 10% to 50% of regretted purchases could save each user $18–$90 per year conservatively, as the $844 baseline only covers social media impulse spending.

## 2. User

Our primary user is a shopper considering a nonessential purchase with either one product in mind or several alternatives. Examples include a student picking a graduation outfit or a gamer choosing a console for specific games. Secondary users are invited friends who give advice without creating an account, while buyers are users who purchase through our affiliate links. Group chats make it hard to compare feedback, separate personal taste from relevant advice, and retain the reasoning behind a decision.

Revenue Model: MindSpark is free for users. Our revenue model combines sponsored products, affiliate links, and cashback:

- Sponsored Products: Retailers pay to display their products to relevant shoppers. These products are matched to users' needs, styles, and budgets, and are clearly labeled as ads.

- Affiliate Links: Both sponsored items and eligible user-submitted links are converted into tracked affiliate links, earning MindSpark commissions on qualifying sales.

- Cashback: Some products may offer cashback when users purchase through tracked links. Part of the commission can be shared with users as an incentive to shop through MindSpark.

Sponsored products will be displayed separately from AI recommendations. Sponsorship, affiliate commissions, and cashback offers will not affect the AI's original recommendations or rankings. The app may also recommend not buying, even when doing so generates no commission.

## 3. MVP

The MVP helps answer “Should I buy this?” and “Which should I choose?” Both accept product links, with screenshots or manual entry as fallbacks, and use a short purchase brief covering intended use or occasion, budget and currency, must-haves, relevant items already owned, and the main uncertainty. Then users can share links to friends. Friends see the product(s) and purchase brief, then give thumbs up (“I support buying this”), thumbs down (“I do not recommend buying this now”), or “Not sure” with an optional reason. After collecting feedback, the app will generate a concise AI summary of friends’ opinions, highlighting key reasons for and against the purchase, common concerns, and areas of disagreement, plus a side-by-side product comparison for “Which should I choose?” to support a more informed final decision.

The MVP displays clearly labeled sponsored products matched to users' needs, styles, and budgets, and simulates converting eligible links, including user-submitted ones, into tracked affiliate links with cashback offers.

Not in the MVP: real ad bidding, affiliate attribution or commission tracking, cashback payments, merchant dashboards, universal category support, live price or inventory guarantees, price tracking, automatic non-sponsored alternative discovery, stranger voting, social feeds, and a learned personal-style recommender.

## 4. Data

Evaluation uses 50 saved product pages, 30 screenshots, 150 team-labeled product records, and 40 written decision scenarios: 10 for each combination of mode (single or multiple products) and category (clothing or consoles). Scenarios include conflicting preferences, unknown specifications, ties, no friend responses, all candidates failing a requirement, and justified buy, do-not-buy-now, or insufficient-information outcomes. Negative cases include both timing concerns and poor fit, testing that explanations preserve these differences without creating separate voting categories. Synthetic comments include sarcasm, negation, conditional statements, and off-topic remarks. We will also create a small sponsored product catalog with product details, affiliate links, and simulated cashback offers to test product matching and link tracking.

## 5. Models and APIs

- Extraction: Read Open Graph and schema.org Product metadata first. Use a small vision-language model for screenshots and unstructured text, returning fields in a fixed schema with source evidence. Require user confirmation of consequential fields. A price must match the selected variant, currency, and price type; appearing somewhere in a page is insufficient. Ambiguous prices remain unknown.

- Feedback synthesis: An LLM clusters comments into themes while preserving disagreements and conditions, citing comment IDs and short excerpts. Code verifies ID and excerpt matches, while semantic support is evaluated separately, since ID validation alone does not prevent misrepresentation. For example, if a user needs a warm winter jacket and most friends vote yes for style while a few warn about poor insulation, the summary highlights the feedback most relevant to the user's needs rather than just reporting raw vote counts. This may lead the user to reconsider the purchase despite the majority vote.

- Decision support: Use the LLM to generate an evidence-grounded recommendation based on the user’s requirements and friends’ feedback. The LLM evaluates product information and friends' feedback in the context of the user's purchase brief, including intended use, budget, must-have requirements, and existing possessions. Rather than treating every vote or comment as equally relevant, it identifies which considerations matter most for the specific decision. For a single product, it highlights requirement fit, potential deal-breakers, and unresolved uncertainties. For multiple products, it compares eligible alternatives and explains trade-offs. Hard constraints and vote counts are handled programmatically, while the LLM provides contextual interpretation without introducing unsupported product claims. The final decision remains with the user.

- Cost: Measure the complete workflow, including image processing, extraction, summaries, retries, and clarification calls. The previous $0.03 estimate is an unvalidated reference, not a committed unit cost. Report median and high-percentile API cost per decision and infrastructure costs separately.

- Monetization: Match sponsored products to users' needs and simulate converting eligible product links into tracked affiliate links with optional cashback offers. Keep sponsored products separate from AI recommendations.

## 6. Evaluation

The MVP evaluation focuses on whether the implemented functions work accurately and reliably. A recommendation is acceptable when it respects confirmed requirements, represents feedback accurately, explains relevant trade-offs, and acknowledges uncertainty. There is not necessarily one objectively correct product.

For the decision support function, we will use a three-arm randomized A/B/C test comparing (A) a standard poll with raw comments, (B) a poll with AI-generated comment summaries, and (C) a poll with contextual AI decision support. The primary metric will be decision quality, measured by alignment with predefined purchase requirements and constraints. Secondary metrics will include decision confidence, decision time, and perceived helpfulness. Comparing B against A will isolate the value of comment summarization, while comparing C against B will measure the incremental value of LLM-powered decision support. We will also evaluate the factual accuracy and evidence grounding of AI-generated explanations.

## 7. Risks

| Risk | Mitigation / fallback |

| --- | --- |

| Users have no saved history or friends do not respond. | Use the purchase brief, show a provisional assessment or comparison, and ask a focused question when necessary. Do not fabricate preferences or social consensus. |

| Retailer pages block requests or extracted fields are ambiguous. | Offer screenshot and manual entry, retain source evidence, and require confirmation of consequential fields. Saved snapshots test extraction but do not establish live-site reliability. |

| Comments are summarized inaccurately despite valid citations. | Show supporting excerpts and original comments; evaluate semantic support. If evidence checks fail, omit the synthesis and show verified counts and original feedback. |

| The model invents specifications or ignores constraints. | Use sourced facts and deterministic constraint checks. Leave unsupported facts unknown and request clarification before recommending on that basis. |

| Sponsored products or cashback offers may influence user decisions. | Clearly label sponsored products and simulated cashback, keep ads separate from AI recommendations, and ensure sponsorship does not affect rankings. |

## References

[1] Berger, C. (2023, September 19). Millennials and Gen Z are filled with regret over things they bought because of social media. Fortune (reporting a Bankrate survey of 3,500+ U.S. adults). https://fortune.com/2023/09/19/millennials-gen-z-regret-impulse-shopping-social-media/

[2] The Motley Fool. (2025). America’s wasteful spending habits: From DoorDash to dead subscriptions (survey of 2,000 U.S. adults, May 2025). https://www.fool.com/money/research/wasteful-spending-statistics

[3] University of Michigan Deep Blue Data. Impulse buying: Designing for self-control with e-commerce (dissertation studies 3-5). https://deepblue.lib.umich.edu/data/concern/data_sets/m039k5047
