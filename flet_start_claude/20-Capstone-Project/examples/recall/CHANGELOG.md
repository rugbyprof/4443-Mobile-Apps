# Changelog

What changed in each version people were given. Newest first.

*(Recall was written for the course as 1.1.0 in one go. The 1.0.0 entry is the story it tells, so the settings table can show how a migration upgrades an older database: `tests/test_repository.py` proves it.)*

## 1.1.0 (build 2) - 2026-12-18

- **Settings**: new cards per day, light/dark/system, the library's address. Stored in the database (migration 2: a 1.0.0 database is upgraded on the first start, and keeps every deck).
- **Statistics**: streak, answers today, remembered in the last 30 days, cards learned, the last and next 7 days.
- The deck list no longer shows answers.

## 1.0.0 (build 1) - 2026-12-11

- Decks and cards: add, edit, delete, search.
- Studying with spaced repetition: Again, Hard, Good, Easy.
- The deck library: download shared decks.
- A log file and an About sheet.
