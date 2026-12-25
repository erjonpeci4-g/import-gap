# Import Gap

Kosovo bought goods for €7.06 billion from abroad in 2025. Import Gap shows which products those are, who sells them, at what price per kilo, how fast they grow, and which ones look realistic to make in Kosovo, with every reason shown. In English and Albanian.

It is for someone thinking of starting or growing a business. It is not investment advice.

## Open it

```
python start.py
```

Needs Python 3.9 or newer. Nothing is installed or downloaded: the data is in one small file. It opens at http://127.0.0.1:8032.

## What it is built on

- **Official figures only.** Kosovo's own trade from Eurostat (table DS-059341: value, weight, selling country, 2004 to 2025, and monthly to October 2026) and from the Kosovo Agency of Statistics. Harvests and factory output come from the agency too.
- **2.2 million numbers in 92 files.** The two sources agree within 1% on 99.8% of 17,638 product-years.
- **Every number has a link** to its official table at the bottom of each product.

## How good is the score?

We ranked products with data up to 2019 only, then checked which ones Kosovo really sold much more of abroad in 2023 to 2025.

| First 50 by | Came true | Likely range |
|---|---|---|
| Our fit score | 36 | 30 to 42 |
| Largest imports first | 34 | 28 to 41 |
| Largest exports first | 30 | 23 to 37 |
| Picking at random | 19 | |

So the score is far better than chance, but **not clearly better than simply taking the largest imports**. For products Kosovo hardly sold abroad, the largest imports did better (24 against 19), so the app orders that list by size. What the score adds is the reasons. The test counts exports, because Kosovo publishes no production by product over the years, and exports can include goods only passing through.

## Mistakes the checks caught

- The agency's 2018 chapter table adds up to €14.4 billion of imports. Its own product table says €3.3 billion. That year of that table is blocked.
- Electricity has a meaningless weight (up to €41,658 a "kilo"), so it gets no price per kilo.
- In 2011 and 2012 the selling country is missing for most electricity.
- Two factory tables say 2023 in their title and hold 2022.
- Furniture in 2024 is €49.8 million at the agency and €45.8 million at Eurostat. The app shows both.

## Run the whole pipeline

Needs Docker and about 4 GB of free memory.

```
python up.py
```

It starts Postgres and Airflow, runs once, and then every Monday. Airflow's page is at http://127.0.0.1:8042. Stop it with `python up.py stop`.

The five steps are plain commands and can be run by hand: `python -m pipeline.fetch`, `load`, `model`, `rank`, `publish`. Refill old years with `python -m pipeline.fetch --years 2012-2014`. The first download takes about 15 minutes, a weekly run about one. GitHub Actions runs the same steps every Monday, so the laptop can be off.

## Credits

- Kosovo Agency of Statistics, [ASKdata](https://askdata.rks-gov.net). Eurostat, [Comext](https://ec.europa.eu/eurostat/web/international-trade-in-goods), reused with credit under its copyright policy.
- The idea of replaceable imports in Kosovo was first worked on by [FLOSSK's MERIKS project](https://flossk.org/projects/most-easily-replaceable-imports-in-kosovo-meriks/). Import Gap adds weekly updates, prices and trends, a score tested on the past, and a check against what partner countries report.
- The short product names in both languages were written by an AI model from the official descriptions, which are always shown beside them.
