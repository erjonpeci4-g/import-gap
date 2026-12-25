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
