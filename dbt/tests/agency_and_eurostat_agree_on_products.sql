{{ config(severity='warn') }}
-- Products where the two disagree by more than 5% and EUR 100,000: kept, but marked in the app
select product, year, import_eur, ask_import_eur from {{ ref('product_year') }} where year between 2010 and 2025
and abs(import_eur - coalesce(ask_import_eur, 0)) > greatest(0.05 * import_eur, 100000)
