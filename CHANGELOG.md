# Changelog

All notable changes to the Liturgical Greek course, newest first.

## [Unreleased]

### Added
- **History before the fresh repository** (`HISTORY.md`): the earlier changelog, with private details taken out. Linked from the README and from 1.0.0 below.
- **Decisions so far** (`DECISIONS.md`): twelve settled questions and the reason for each, linked from `AGENTS.md`, the README and the contributor page.

### Changed
- The study page's Sunday at church card no longer gives the Orthros and Liturgy times. Study page mirrored to `docs/study/`.
- The Sunday lesson, in the channel and from the personal bot, no longer gives the Orthros and Liturgy times. The bot's service reminders are unchanged.
- Lesson cards on the study page: lines of one sentence sit together, with a divider only between sentences, and each Greek line has a small number. The card's title, Play all and Slow stay in view while scrolling a long card. Study page mirrored to `docs/study/` (artifact version 1796617552-943b).
- The personal bot is now [t.me/EnunciationBot](https://t.me/EnunciationBot), in the README, the how-to page, the study page and `bot/parish.json`. Study page mirrored to `docs/study/` (artifact version 1796526002-3c90).
- The bot's personal daily lesson goes at the same time as the channel's, `channel_time`, and its buttons and welcome message say so. The `lesson_time` setting is retired and ignored.

## [1.0.0] - 2026-12-05

The repository starts afresh with the course as it stands: the 24-week course and the weeks after it in `data.json`, the study page in `docs/study/` with its recordings, the workbook, tracing sheets and Anki decks, the church calendar, the daily Telegram channel lesson and the personal bot. Earlier history is not carried over; the earlier changelog is in `HISTORY.md`.

- The parish's time zone, service times and extra services are read from the `PARISH` secret. `bot/parish.json` holds example values and `bot/services.json` is empty.
- The daily channel lesson's workflow runs every hour and posts once a day, at the channel time in the parish settings.
- `tools/check_names.py` also blocks a few more private words and personal email addresses, stored only as salted hashes.
