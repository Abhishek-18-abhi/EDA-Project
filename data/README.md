# Dataset provenance and definitions

Source: Shivam Bansal, [Netflix Movies and TV Shows](https://www.kaggle.com/datasets/shivamb/netflix-shows), CC0: Public Domain according to the Kaggle dataset page.

Download endpoint: https://www.kaggle.com/api/v1/datasets/download/shivamb/netflix-shows

The bundled 2021 snapshot has 8,807 rows and 12 original fields:
show_id, type, title, director, cast, country, date_added, release_year, rating, duration, listed_in, description.

The data reflects catalogue listings and reported country associations. It does not contain current availability, viewer ratings, views, subscribers, revenue or profit.

Engineered fields: added_year, added_month, addition_gap_years, movie_minutes, tv_seasons, country_count, genre_count, primary_country, primary_region. Unknown country labels are excluded from known country association counts. A title linked to multiple countries or genres counts separately in each relevant group. Within a region the title is counted only once. The fixed region convention is defined explicitly in utils/data_loader.py. Russia and the Soviet Union are mapped to Europe, and Turkey, Cyprus, Armenia, Azerbaijan, Georgia and Kazakhstan to Asia; these are analytic conventions, not geopolitical assertions. Historical country labels are retained as recorded.

Cleaning trims whitespace, removes duplicates, fills missing categorical text with "Unknown", recovers three durations in the rating field where duration was null, parses dates, and flags negative addition gaps. Missing dates and outliers are not arbitrarily imputed or dropped. Raw data is unmodified.

Raw CSV SHA-256: `df1f4ad2027a5a14c3a33932ef0d4054565ff88adf92b7f263601b70fdc6f3f3`
