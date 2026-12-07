# Liturgical Greek

A 24-week course for learning liturgical Greek well enough to follow the Divine Liturgy of St. John Chrysostom. It includes a study page, printable tracing sheets, a printable workbook, and a daily Telegram lesson with spaced-repetition flashcards. Each lesson goes from the alphabet to full service texts, with Greek, transliteration, a word-for-word gloss and grammar notes. After Week 24 the course goes on with no end: each week follows the coming Sunday and brings its hymn, the apolytikion sung that Sunday: a great feast's while its afterfeast lasts, a Sunday's own (Thomas Sunday, the Sunday of the Holy Cross), or else the resurrection apolytikion of the Sunday's tone, with two rows from the lessons to go over each day.

## Use it

- **Study page:** [tjm1-1.github.io/liturgical-greek-bot/study](https://tjm1-1.github.io/liturgical-greek-bot/study/). Opens on the current week, by your start date or at your own pace (**Go at my own pace**, then **Next week**). **Flashcards** (in the menu) has one-row cards in sets by phase, on a six-box schedule, saved on your device. Each column (Greek, transliteration, gloss, English) can be hidden to quiz yourself. **Printables** (under Reference) has every download: the workbook with tick boxes (PDF and Word) and tracing sheets for any section of the Divine Liturgy. **About this app** (under Reference) explains how the parts fit together. The page is served from `docs/study/`, which holds the current version as published.
- **Printables:** [tjm1-1.github.io/liturgical-greek-bot](https://tjm1-1.github.io/liturgical-greek-bot/). The workbook and tracing sheets, downloadable by anyone, plus optional [Anki decks](https://tjm1-1.github.io/liturgical-greek-bot/anki.html).
- **Daily lesson:** join [t.me/LiturgicalGreek](https://t.me/LiturgicalGreek). A new lesson posts every morning, through the 24 weeks and on after them, Sunday by Sunday.
- **Your own pace, plus service reminders:** open [t.me/EnunciationBot](https://t.me/EnunciationBot) and tap **Start**. Your Week 1 begins that Monday (or the next one). /next sends the next lesson any time, /pause and /resume stop and restart the daily lesson. You choose reminders before the livestreamed Sunday Orthros, Sunday Liturgy and feast-day services. The first reply can take up to 5 minutes. /stop deletes you.

## Privacy

The bot stores only the number Telegram uses to reach your chat, your start date, your on/off choices, the weeks you mark done, the date your last lesson was sent and, while you are paused, the date you paused. It never stores or logs names, usernames, phone numbers or anything you type. The list is encrypted (AES-256-GCM) and kept as a single replaced commit on the `bot-state` branch, so the public repo shows only unreadable bytes. /stop, or blocking the bot, deletes your entry.

## How the week works

| Day | Lesson |
| --- | --- |
| Mon to Thu | A quarter of the week's new lines each day: Greek, transliteration and gloss |
| Fri | Read the whole lesson aloud with the transliteration covered |
| Sat | Preview Sunday's hymns and Gospel on the [GOARCH Digital Chant Stand](https://dcs.goarch.org) |
| Sun | No new cards. Follow the service. |

Plan on 15 to 30 minutes a day, six days a week. The course order is the alphabet and sounds, the people's responses, the Divine Liturgy in service order, Vespers and Orthros, then the texts that change week to week. Lessons for Nativity, Theophany, Great Lent and Pascha (May 2, 2027) are pulled forward to land before each feast.

Transliteration follows the style of a common parish edition of the Liturgy: ου = u, χ = h, αι = e, and η/ι/υ/ει/οι written "ee" or "i" word by word.

## What's in this repo

| File | Purpose |
| --- | --- |
| `data.json` | All 24 lessons, the Sunday and feast hymns for the weeks after them, plus the introduction pages |
| `bot/send_lesson.py` | Builds the day's Telegram message from `data.json` and sends it |
| `bot/parish.json`, `bot/parish.py` | The parish's settings: time zone, daily lesson time, Sunday Orthros and Liturgy times, the service book's name, the links to the course page and the bot, and the channel's first Monday. The file holds example values; the real ones, and the parish's own extra services, are in the `PARISH` secret, so the public files don't say where or when the parish meets. `send_lesson.py` and `bot.py` build their button labels and messages from them |
| `calendar/churchcal.js`, `calendar/churchcal.py` | Church calendar for any date: Pascha, fixed and movable feasts, named Sundays, fasting level and tone of the week. Same results in the browser and in the bot |
| `tests/test_churchcal.js`, `tests/test_churchcal.py`, `calendar/churchcal_checks.json` | Checks the calendar against published values and that both versions agree |
| `.github/workflows/daily.yml` | Runs the send once a day, at the channel time in the parish settings |
| `bot/bot.py`, `.github/workflows/bot.yml` | Personal lessons, Start/Stop buttons and livestream reminders. Each run listens for 5.5 hours, then starts the next one, and starts the channel lesson at its time |
| `tests/test_bot.py`, `tests/test_build_audio.py` | Check the bot's scheduled sends with a stand-in for Telegram, so nothing is sent, and what the recording tool gives the voice |
| `tools/build_anki.py` | Builds the optional Anki decks in `docs/anki/` from `data.json` |
| `tools/build_audio.py`, `.github/workflows/audio.yml` | Records the Greek on the study page (lesson lines and headings at normal and slow speed, words in notes and tables at normal speed) with the Azure Greek voice `el-GR-NestorasNeural` into `docs/study/audio/`. Run it from **Actions → Record Greek audio → Run workflow** after a lesson change; it records only new lines and opens a pull request |
| `bot/services.json` | Extra livestreamed services (feasts) as `{"date", "time", "name", "kind"}`; `kind` "orthros" or "liturgy" replaces that day's usual Sunday time. Empty here: the bot takes the list from `services` in the `PARISH` secret when it has one |
| `docs/` | The printables site (GitHub Pages): workbook, tracing sheet PDFs and the tracing builder |
| `docs/study/` | Copy of the current study page, updated each time the page is published. Workbook downloads there work only inside Claude; use the printables site for them |
| `AGENTS.md` | Source material and rules for anyone working on the course. `CLAUDE.md` and `.github/CONTRIBUTING.md` point to it |
| `DECISIONS.md` | Questions already settled, and why |
| `CHANGELOG.md` | Every change, newest first |
| `HISTORY.md` | The changes made before the repository started afresh |

## Rules for contributors

Before changing anything, read [`AGENTS.md`](AGENTS.md) . It lists the source material, where each source lives in this repo, and the rules for putting lessons together: never alter source texts, the book's transliteration style, the lesson format and the repo rules. It applies to people and AI assistants alike. [`DECISIONS.md`](DECISIONS.md) lists the questions already settled, and why.

## Run your own copy

The full guide, with forking, Pages, the bot, editing lessons, the text rules and pull requests, is **[Work on Liturgical Greek](https://tjm1-1.github.io/liturgical-greek-bot/contribute.html)**. The short version:

1. Fork this repo.
2. Create a Telegram bot with [@BotFather](https://t.me/BotFather) and add it as an admin of your channel.
3. In your fork, go to **Settings → Secrets and variables → Actions → New repository secret**. Name it `TG_TOKEN` and paste the bot token. Add a second secret, `STATE_KEY`: a long random line of your own. It encrypts the bot's subscriber list, so the token can be changed later without losing the list. Keep a copy and never change it.
4. In `.github/workflows/daily.yml`, replace the chat id with your channel's id.
5. To send a day by hand, open **Actions → Daily Greek lesson → Run workflow** and enter a date (`YYYY-MM-DD`), or leave it blank for today.

Preview a day locally without sending anything:

```
python3 bot/send_lesson.py 2026-12-07 --dry
```

On Windows, write `py` in place of `python3`. To preview today's lesson (no date), Windows also needs `py -m pip install tzdata` once.

The public channel counts its weeks from `CHANNEL_START` in `bot/send_lesson.py`. The bot and the study page use each person's own start date, or their own pace.

Rebuild the Anki decks after a lesson change: `pip install genanki`, then `python3 tools/build_anki.py`.

## Sources

- Greek liturgical texts are checked against the parish's printed Divine Liturgy and the [GOARCH Digital Chant Stand](https://dcs.goarch.org).
- Feast and fasting dates follow the [GOARCH calendar](https://www.goarch.org/chapel/calendar): fixed feasts on the Revised Julian calendar, the movable cycle from each year's Orthodox Pascha. Sunday names and fasting are checked against GOARCH's Online Chapel calendar (2024–2028), and tones of the week against the [OCA daily readings](https://www.oca.org/readings).
- Liturgy texts in `data.json` keep the parish book's English exactly as printed (the `book` field). Page scans and the book PDF are not included.

## License

- Code (`bot/`, `calendar/`, `tools/`, the workflows): [MIT](LICENSE)
- Lesson writing in `data.json` (glosses, grammar notes, explanations, schedule): [CC BY-SA 4.0](LICENSE-CONTENT)
- The Greek liturgical texts themselves are centuries old and in the public domain.
