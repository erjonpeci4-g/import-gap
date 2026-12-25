# Import Gap: plan, decisions, results

Which products does Kosovo buy from abroad year after year, who sells them, at what price, and which look realistic to make here?
For someone thinking of starting or growing a business. Never investment advice.

## Decisions
- **Eurostat holds Kosovo's own trade.** The agency's table has values only. The same Kosovo figures sent to Eurostat (table DS-059341) also have weight, selling country and 6-digit products since 2004. So price per kilo and sellers are Kosovo's own figures, not guesses from partners. The agency's table stays as a second source that must agree.
- **Kosovo Customs:** its public site offers a tariff look-up and no trade table to download, so it is not used. UN Comtrade needs an account: skipped.
- **Partner reports ("mirror")** are used for what they are good at: a cross-check of size.
- **Airflow, Postgres, dbt** as suggested. Steps are plain commands, so Airflow, GitHub Actions and a person run the same thing.
- **Similar small countries:** Albania, North Macedonia, Montenegro, Bosnia and Herzegovina, Moldova, Georgia. Chosen for size, income and data in the same table, before any result.
- **Ruled out beforehand:** things that do not grow here (bananas, rice), fuels and power, arms, medicines from blood, vehicles, second-hand goods. The list is `dbt/seeds/products.csv`, column `ruled_out`.
- **Names:** the short English and Albanian product names were written by an AI model from the official descriptions. The official text is always shown beside them.

## How the ranking is tested (written before any result)
- **Question:** using only data up to year T, does the top 50 hold more products whose exports really rose later than simple lists do? Kosovo publishes no production by product over the years (factory output exists for 2022 and 2023 only), so exports are the measure of "made here". Exports can include goods only passing through; that limit is stated.
- **Products:** four-digit products with imports of at least EUR 1m a year (average T-2 to T), not ruled out, and still in the product list later.
- **It came true if** average exports in T+4..T+6 are at least double the T-2..T average and at least EUR 250,000 a year higher.
- **Development years:** T = 2009 to 2013 (outcomes up to 2019). The choice between equal and learned weights is made here, leaving out one year at a time.
- **Test year, scored once:** T = 2019, outcomes 2023 to 2025.
- **Compared with:** largest imports first (the main baseline), largest current exports first (a hard one), and chance.
- **Reported:** hits in the top 50, with a range from resampling products 2,000 times, plus average precision. Whatever comes out is published.

## Results (2026-12-25)
- **One-off test, 2019 to 2023-2025:** 342 products, 128 came true. Top 50: our score 36 (range 30 to 42), largest imports 34, largest exports 30, chance 18.7. Ours minus largest imports: -6 to +9, so no clear winner. Average precision 0.687 / 0.631 / 0.601. Points were committed (`e5700c2`) before the test ran.
- **Among 197 products hardly exported before:** ours 19, largest imports 24. The score leans on existing exports (38 of 100 points), which cannot help there. Not re-tuned afterwards; that list in the app is ordered by size instead.
- **On the development years** learned points beat equal points (average precision 0.433 against 0.380) and largest imports (0.257). Much of that lead did not carry over to 2019.
- "Related goods sold abroad" got 0 points when learned, so it is not shown.
- **Data:** 2,185,622 numbers, 92 files, 14 MB of snapshots. First download about 15 minutes (one request at a time per site). Airflow run 58 s, GitHub run 96 s.
- **Two sources agree** within 1% on 99.78% of 17,638 product-years.
- **Partner check:** for 344 products over EUR 1m, partners report 0.94 of what Kosovo counted (median); 321 of 344 are between half and double.
- **Finding:** Kosovo bought 56.4 million kg of plain bottled water abroad in 2025 (about 56 million litres), 3.8 times the 14.8 million of 2010, for EUR 15.8m. 35.3 million came from Albania, whose own figures say 36.5 million. Kosovo also sells more water now: 20.9 million kg, from 0.4 million. The official group is plain and mineral water without sugar, and also covers ice.

## Changed on the way
- `load` used to drop its log table, which also dropped the views built on it. A test failed on the second run; it now empties the table.
- Factory matches need 60% overlap and skip catch-all classes, after a look at 40 random matches showed vague ones ("vacuum cleaners" through "other machinery").
- The revisions table is empty so far: it fills when an official number changes between two weekly runs. A database test proves it with a changed number.

## Not done
- No trade below country level, no company names: not published openly.
- 6-digit descriptions exist in English only.
- Kosovo's farm harvests are matched to 13 products by our own list (`FARM` in `pipeline/sources.py`).
- Existing tools beside MERIKS: the agency's own table browser, and general trade sites such as the Observatory of Economic Complexity and Trade Map. They show trade; they do not explain or test a "could be made here" score for Kosovo.
