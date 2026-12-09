# Working on Liturgical Greek

Read this before changing anything in this repo. It applies to everyone: people, Claude, Fable, Codex, Copilot and any other assistant. This file is the only full copy of the rules; `CLAUDE.md` and `.github/CONTRIBUTING.md` point here. The same rules, with how-to steps, are on [Work on Liturgical Greek](https://tjm1-1.github.io/liturgical-greek-bot/contribute.html).

The course teaches liturgical Greek well enough to follow services in a GOARCH parish. Everything in it is assembled from the source material below, following the rules below. Questions already settled, and why, are in [`DECISIONS.md`](DECISIONS.md).

## Source material

Use these in this order. A higher source wins over a lower one.

1. **The parish book.** *The Divine Liturgy of St. John Chrysostom / Η Θεία Λειτουργία Ιωάννου του Χρυσοστόμου*, with Greek, transliteration and English in parallel columns. It is the standard for all three.
   - In the repo: `docs/tracing/liturgy.json` is the transcription of book pages 3 to 34, in service order, one row per line with Greek (`g`), transliteration (`tr`), English (`e`) and page. Correct that copy; the study page's copy in `docs/study/` follows when the page is next published. In `data.json`, every `greek` block with a `bnote` comes from the book: `rows` carry the book's Greek and transliteration, `book` is the book's English exactly as printed, and `bnote` gives the page and any real difference.
   - Not in the repo: the book itself, its page photos and its PDF (publisher's copyright; `.gitignore` keeps them out). Only pages 3 to 34 have been transcribed. For anything else in the book, ask the maintainer for a photo of the page. Never reconstruct it.
2. **GOARCH Digital Chant Stand** ([dcs.goarch.org](https://dcs.goarch.org)) and goarch.org, for texts the book doesn't print: Vespers, Orthros, hymns, readings. In `data.json` these are the `greek` blocks without a `bnote` (Lessons 5, 7 and 18 to 24, the feast add-ons and the hymn pages after Week 24): `src` links the Chant Stand page, and `tr` is the Chant Stand's English exactly as printed there. Check any change to them against the Chant Stand and give the link.
3. **The GOARCH calendar** ([goarch.org/chapel/calendar](https://www.goarch.org/chapel/calendar)) for feasts, Sunday names and fasting: fixed feasts on the Revised Julian calendar, the movable cycle from the Orthodox Paschalion. In the repo: `calendar/churchcal.py` and `calendar/churchcal.js` (one engine, two languages, same results), checked by `calendar/churchcal_checks.json` (whose `_sources` lists what each check came from) and `tests/test_churchcal.py` / `tests/test_churchcal.js`. Parish service times come from the parish calendar and go in the `PARISH` secret (see `bot/parish.py`), never in the public files.
4. **The 24-week Liturgical Greek curriculum** for lesson order, grammar notes and practice design. In the repo it is `data.json`: the intro pages (`start`, `sounds`, `plan`, `practice`), `lesson-1` to `lesson-24`, the feast add-ons (`addon-a` to `addon-c`) and the reference pages. Where the curriculum's text differs from the book, use the book's and note the difference in `bnote`.

## Never alter source texts

Liturgical and scriptural texts are reproduced exactly as the source prints them: the parish book first, then GOARCH or another named source. This covers the Greek (letters, accents, breathings, capitalization, punctuation), the transliteration and the English.

- Never reword, paraphrase, modernize, shorten, "correct", swap in another translation, or fill gaps from memory, for any reason: copyright, consistency, readability, space, or a curriculum's version.
- If a source seems to have an error, or two sources differ, show it exactly as printed and say so. Never fix it silently.
- If a needed text isn't available from a source, leave it out and say so. Don't write a substitute.
- Never type liturgical Greek from memory. Copy it from the book transcription or the Chant Stand. Flag anything you could not check.
- This applies everywhere: `data.json`, the study page, the workbook, printables, Telegram lessons, Anki decks and any new file.

## Transliteration

Match the book's style, not the curriculum's "Sounds like" scheme. When the word appears in the book, copy the book's spelling of it.

- ου = u (tu Kyriu, eaftus, endoxu). Never "ou".
- η, ι, υ, ει, οι are written "ee" where the book does (eemas, eemon, eerini, ees, eeparhon), otherwise "i" (Pnevmati, tin, si).
- γ = gh (Aghio, panaghias); y before e/i (Monoyenis).
- χ = h in most words (hariti, eeparhon, akrantu), but Christ stays Christo/Christe.
- αι = e (ke). ἀεί = aee. Kyrie keeps y. τῷ = toh.
- No accent marks. Speaker labels: IEREFS/PRIEST, LAOS/PEOPLE.

## How a lesson is put together

- **Each text:** the book's Greek, the book's transliteration, a word-for-word gloss, the book's English, then the grammar point. The lesson cards on the study page show the Greek, the transliteration and the English; the gloss stays in `data.json` for flashcards, the Anki decks and the workbook.
- **Order:** alphabet and sounds, the people's responses, the Divine Liturgy in service order, Vespers and Orthros, then the texts that change week to week. Lessons for Nativity, Theophany, Great Lent and Pascha are pulled forward to land before each feast.
- **Practice:** 15 to 30 minutes a day, six days a week. One-row flashcards on a six-box spaced-repetition schedule. Everything has to work on an Android phone.
- **Format of `data.json`:** see "Edit a lesson" on the [contributor page](https://tjm1-1.github.io/liturgical-greek-bot/contribute.html).

## Recorded audio

- The study page's speaker buttons play recordings in `docs/study/audio/`, made by the Azure neural Greek voice `el-GR-NestorasNeural` from the Greek exactly as stored in `data.json` and the page: `<id>.mp3` at normal speed, plus `<id>-slow.mp3` for each line of a lesson text, letter, letter pair and Greek heading. Greek words inside notes, tables and lists, and the lines of Follow the Liturgy (`docs/study/liturgy.json`), get the normal recording only. `<id>` is the first 16 hex characters of the SHA-256 of the text. `index.json` lists id, text and whether there is a slow recording. Anything with no recording falls back to the device's own Greek voice.
- To record new or changed lines, merge the lesson change to `main`, then run **Actions → Record Greek audio → Run workflow**. It records only lines without files and opens a pull request with them. The key lives in the `Speech` environment (`AZURE_SPEECH_KEY`, `AZURE_SPEECH_REGION`), limited to `main`. Never commit, paste or print it.
- `python3 tools/build_audio.py --list` counts the missing lines without the key. Don't hand-edit or replace the recordings.

## Repo rules

- Work on a branch and open a pull request. Don't push to `main`.
- Never commit, paste or print the Telegram bot token. It lives only in the `TG_TOKEN` secret.
- Never use the owner's real name anywhere: files, commits, issues, pull requests, comments or messages. Call the owner tjm1-1. Nothing public names the parish, its city or address, or any person, and no personal email address goes in a file or commit: commit with GitHub's private noreply address. `python3 tools/check_names.py` checks the repo, and every pull request runs it.
- No private word goes in the repo in any form: not in plain text, not hashed, not encoded. The words the name check looks for live only in the `NAME_GUARD` secret, as keyed hashes made with the secret's own random key. To add one, see `python3 tools/check_names.py --add`.
- Before anything goes public, every pull request included, sweep it for anything that could lead to a real person or the parish: names, usernames and linked accounts, places, service times, time zones, links, file metadata, and clues that only give it away in combination. Look for it as someone trying to find them would.
- Don't touch the `bot-state` branch. The bot writes it.
- `docs/study/` is a byte-for-byte copy of the published study page. Don't edit it by hand; the maintainer refreshes it when the page is published. Lesson text is changed in the top-level `data.json` and the book transcription in `docs/tracing/liturgy.json`.
- To change the study page itself (its layout, flashcards, calendar or buttons), open an issue that describes the change. The page's original is not in the repo, so a pull request cannot change it.
- The maintainer builds and tests a study page change in the page's private original, then mirrors the finished page to `docs/study/` in one pull request with a CHANGELOG line. Learners see the change only once that pull request merges. The original can't play the recordings in `docs/study/audio/` and uses the device's own Greek voice instead, so check the speaker buttons again on the github.io copy after the merge. A new page at the site root (`docs/*.html`) is not part of the study page: it goes straight into a pull request and is checked on github.io once merged.
- After a lesson change, rebuild the Anki decks (`python3 tools/build_anki.py`). After a calendar change, run `python3 tests/test_churchcal.py` and `node tests/test_churchcal.js`.
- Keep it lean: free to run, GitHub Actions only, no AI API in the bot.
- Add a line to `CHANGELOG.md` under **[Unreleased]**. In the pull request, name the book page or source link for every text added or changed.
- Write plainly. No first person, process notes or verification remarks in anything learners see.
- No tool or AI branding anywhere: no "Generated with/by" footers, no AI `Co-Authored-By` lines, no AI session or thread links, in issues, pull requests, comments, commits or files. Commit under your own name or as tjm1-1, never under an AI git identity such as `Claude <noreply@anthropic.com>`: a squash merge turns every commit author into a `Co-authored-by` line on `main`. `tools/check_credits.py` checks every pull request's commits.
