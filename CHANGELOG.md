# Changelog

All notable changes to the Liturgical Greek course, newest first.

## [Unreleased]

### Added
- **Listening check** (`docs/listen.html`): the short list of recordings to hear once, each with its own play button and a Bad box.
- **60-second taster** (`docs/taster.html`): reads Κύριε, ἐλέησον. one word and one letter at a time, then the whole line and where it comes in the service, with a link preview image.
- **Follow the Liturgy** on the study page: the Divine Liturgy from the parish book in service order, one section at a time. The current line is large with its transliteration, English and play button; Next and Back move line by line into the next section, and a Sections list shows how many lines of each section are learned.
- **Listen** on the study page: two listening games, Which line? (Which letter? in Weeks 1 and 2) and Missing word, ten rounds each.
- **Week ring** under Today's practice: six days, Monday to Saturday, filled by a finished practice or flashcard session.
- **Moved from another phone?** on the start screen, and a one-time offer on a new phone to count earlier weeks as studied.
- **Share** buttons on lesson sentences and the Today's practice done screen: an image of the Greek, transliteration and English with its source.
- **Today's practice** button on the study page's This week: one tap runs the day's practice (due flashcards, new cards, one line of the week's lesson to hear and say aloud, then done), Short, Standard or Long, with what each holds today shown under it. The bot's personal lessons link to it.
- **History before the fresh repository** (`HISTORY.md`): the earlier changelog, with private details taken out. Linked from the README and from 1.0.0 below.
- **Decisions so far** (`DECISIONS.md`): twelve settled questions and the reason for each, linked from `AGENTS.md`, the README and the contributor page.

### Changed
- Recordings: the voice is given each letter and letter pair as its sound, joins a shortened word (ὑπʼ, διʼ) to the next word, and no longer reads rows named in English.
- New recordings: the Follow the Liturgy lines, the letters and letter pairs as sounds, the shortened words, and the lines still on the device voice. Κ, Π and Τ keep their earlier recordings.
- Recordings cover the lines of Follow the Liturgy (normal speed). Anki decks and the printable workbook (Word and PDF) rebuilt from `data.json`.
- The how-to page says how to catch up on a new phone.
- Study page mirrored to `docs/study/`.
- `AGENTS.md` and the contributor page say how a study page change is tested before it reaches learners, and that speaker buttons are checked again on github.io after the merge.
- The study page's Sunday at church card no longer gives the Orthros and Liturgy times. Study page mirrored to `docs/study/`.
- The Sunday lesson, in the channel and from the personal bot, no longer gives the Orthros and Liturgy times. The bot's service reminders are unchanged.
- Lesson cards on the study page: lines of one sentence sit together, with a divider only between sentences, and each Greek line has a small number. The card's title, Play all and Slow stay in view while scrolling a long card. Study page mirrored to `docs/study/`.
- The personal bot is now [t.me/EnunciationBot](https://t.me/EnunciationBot), in the README, the how-to page, the study page and `bot/parish.json`. Study page mirrored to `docs/study/`.
- `tools/check_names.py` takes the private words from the `NAME_GUARD` secret, as hashes keyed with a random key in that secret; the files no longer hold them. Without the secret only email addresses are checked.
- Two new rules in `AGENTS.md` and the contributor page: no private word in the repo in any form, hashed included, and a privacy sweep before anything goes public.
- Example times in the docs and code are made up.
- The bot's personal daily lesson goes at the same time as the channel's, `channel_time`, and its buttons and welcome message say so. The `lesson_time` setting is retired and ignored.

## [1.0.0] - 2026-12-05

The repository starts afresh with the course as it stands: the 24-week course and the weeks after it in `data.json`, the study page in `docs/study/` with its recordings, the workbook, tracing sheets and Anki decks, the church calendar, the daily Telegram channel lesson and the personal bot. Earlier history is not carried over; the earlier changelog is in `HISTORY.md`.

- The parish's time zone, service times and extra services are read from the `PARISH` secret. `bot/parish.json` holds example values and `bot/services.json` is empty.
- The daily channel lesson's workflow runs every hour and posts once a day, at the channel time in the parish settings.
- `tools/check_names.py` also blocks a few more private words and personal email addresses, stored only as salted hashes.
