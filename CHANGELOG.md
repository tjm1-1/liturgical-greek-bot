# Changelog

All notable changes to the Liturgical Greek course, newest first. Dates are Pacific time.

## [Unreleased]

### Added
- **Thomas Sunday** (the Sunday after Pascha) teaches its own apolytikion, "The tomb being sealed", instead of the First Tone resurrection apolytikion, as the Chant Stand prints for that Sunday. New page `sunday-thomas` in `data.json`, from the [Chant Stand, Divine Liturgy of April 19, 2026](https://dcs.goarch.org/goa_2026/dcs/h/s/2026/04/19/li/gr-en/index.html). Anki decks 8 and All sets rebuilt.
- The bot reads the livestream link from the `LIVE_URL` secret instead of a repository variable, so the link stays out of the public run logs.
- The tracing page checks the jsPDF file it loads from the CDN against a fixed checksum (`integrity`), so a changed file is not run (#36, from t2operator's #73).
- **Transliteration and English under each line** of every lesson card on the study page: the book's transliteration and the English for that line sit directly under the Greek, blurred until the line is tapped; a second tap blurs them again. The **Transliteration** and **English** switches show them clearly on every line. The study translation and the parish book note stay at the foot of the card. Study page mirrored to `docs/study/` (artifact version 1796415056-5312).
- **Start here** note at the top of `AGENTS.md`, `CLAUDE.md` and `CONTRIBUTING.md`, pointing to the plan for the course going on after Week 24 (#82). A rule against tool or AI branding in issues, pull requests, comments, commits and files.
- The study page sets lang="en" and checks the jsPDF file it loads against a fixed checksum (#72). Study page mirrored to `docs/study/` (artifact version 1796420331-6069).
- **Study page on phones:** speaker and Slow buttons, the calendar's week arrows and the small speakers beside Greek words in notes and tables get finger-sized tap areas on touch screens (#92). The closed menu no longer leaves a grey band down the left edge (#93). The top bar fits on narrow screens: tighter spacing, and below 400 px only Ἀμήν shows, without "Liturgical Greek" (#94). Study page mirrored to `docs/study/` (artifact version 1796420184-e071).
- General text tidy-up, and a check for it on every pull request (`tools/check_names.py`). The **Name guard** workflow applies the same tidy-up to new or edited issues, pull requests and comments.
- **Recorded Greek, fixed:** the voice skipped letters with breathings, circumflexes and iota subscripts, so Ἀμήν played as "min" and φῶς as letter names. `tools/build_audio.py` now gives the voice the same words with breathings and iota subscripts left out and every accent written as the modern acute; the text on the page and the file names don't change. The next **Record Greek audio** run makes again every recording whose text has those marks (about 1,300 texts, 1,900 recordings).
- Feast days with Orthros and the Divine Liturgy now send one reminder instead of two, December 2026 included.
- Feast-day reminders for the great feasts from January to December 2027 that don't fall on a Sunday, with one reminder per feast, before Orthros at 9:00 ("Orthros, then Divine Liturgy at 10:00"). The parish hasn't published these times, so they are placeholders, marked `"placeholder": true` in `services.json`. Replace them when the parish posts its schedule.
- **Recorded Greek audio, first run:** 2,183 recordings of 1,513 texts (#57). Seven texts that are only accent or breathing marks have no sound and use the device's voice; `tools/build_audio.py` now notes these instead of failing the run.
- **Recorded Greek on the study page:** every speaker button plays the recording made with the Azure Greek voice `el-GR-NestorasNeural` from `docs/study/audio/`, and falls back to the device's own Greek voice only where there is no recording yet. A **Slow** button sits next to the speaker on each lesson line, letter, letter pair, flashcard and the large Greek heading at the top of each page. Greek words inside notes, lists and tables get a small speaker of their own. Study page mirrored to `docs/study/` (artifact version 1796340745-5ce6) (#50).
- **The channel's lessons go on after Week 24** (#84). Each week now follows its Sunday. Monday to Thursday bring the hymn of that Sunday in four parts, Friday has the whole hymn to read aloud, and each of those five days adds two rows from Lessons 1 to 24 to go over again, the same two for everyone on the same day. Saturday previews the Sunday with a link to that day on the Digital Chant Stand, and Sunday is the service day, as before. The hymn is the apolytikion of a great feast that falls in the week, or else the resurrection apolytikion of the Sunday's tone, taken from the `tone-` and `feast-` pages of `data.json`. The Christmas, Theophany and Pascha hymns come from the pages the course already has. A week whose page is not there yet has review only. On the day after Week 24 the channel gets a short note that the course goes on, in place of the closing post. The feast add-ons go out every year. The personal bot still ends with Week 24 until #85. `tools/check_data.py` builds every day of the two years after Week 24 and a sample of days up to ten years out, for a start on each day of the week, and checks that no Greek is written in the code.
- The **Name guard** workflow also takes the "Generated by" footer that tools add out of new or edited issues, pull requests, reviews and comments (`tools/check_names.py --event`).
- The note at the top of `AGENTS.md`, `CLAUDE.md` and `CONTRIBUTING.md` says the after-Week-24 work (#82) is built by the maintainer.
- **Recorded Greek audio:** `tools/build_audio.py` and the **Record Greek audio** workflow (run by hand) record the Greek on the study page with the Azure neural Greek voice `el-GR-NestorasNeural` into `docs/study/audio/`, from the text exactly as stored: every lesson line, letter, letter pair and Greek heading at normal speed and slow, and every Greek word or phrase in notes, tables and lists at normal speed. Only lines without recordings are recorded, and the files arrive as a pull request. The key lives in the `Speech` environment, limited to `main` (#50).
- **Transliteration on every lesson card** of the study page, in its own section between the Greek and the English, one line per Greek line as the book prints it. It covers and reveals like the English: the **Transliteration** switch hides it behind "Transliteration hidden · tap to show", and a tap on the section shows it. Lines with no printed transliteration are left out. Study page mirrored to `docs/study/` (artifact version 1796331863-38e7).
- **Sunday hymns for the weeks after Week 24** (#83): eight new pages in `data.json`, `tone-1` to `tone-8`, one for the resurrection apolytikion of each tone. Each has the Greek exactly as the Digital Chant Stand prints it in that tone's Sunday Liturgy, a transliteration in the book's style, a word-for-word gloss, a short grammar note and the link to the source page. `tone-1` is the hymn Lesson 23 already teaches, line for line. Tones 2 to 8 have no English translation yet. `tools/check_data.py` checks the new pages against the tone names in `churchcal` and the opening words in Lesson 23. The Anki decks have an eighth set, **Sunday and feast hymns** (70 cards), and **All sets** now holds 694 cards.
- **English for the Sunday hymns:** each tone page (`tone-1` to `tone-8`) carries the English the Digital Chant Stand prints beside the Greek on the same page, exactly as printed (with its `*` marks), set line by line against the Greek. The Anki set of Sunday and feast hymns is rebuilt.
- **Feast hymns after Week 24** (#86): the apolytikion of fourteen great feasts, `feast-<key>` pages in `data.json` for every feast key in the calendar not already in the course (Circumcision, Presentation, Annunciation, Holy Apostles, Transfiguration, Dormition, Beheading of St. John, Ecclesiastical New Year, Nativity of the Theotokos, Holy Cross, Entry of the Theotokos, Palm Sunday, Ascension and Pentecost). Greek and English as the Digital Chant Stand prints them on each feast's Divine Liturgy page, with transliteration and a word-for-word gloss. A week after Week 24 that holds one of these feasts takes its apolytikion. The Anki set of Sunday and feast hymns is rebuilt.
- **English in lines** on every lesson card: the book's English (or the translation, where the book doesn't print the text) is set line by line against the Greek rows, stored as `el` in `data.json` (for example, "of ages. Amen." beside τῶν αἰώνων. Ἀμήν.). Only line breaks are added; joined, the lines give the English exactly as printed, and `tools/check_data.py` checks that. Where English word order differs from the Greek, a line covers more than one Greek row. The study translation is unchanged. Study page mirrored to `docs/study/` (artifact version 1796341266-fd22).
- **Automatic checks** on every pull request and on `main` (`.github/workflows/checks.yml`): the calendar tests, and `tools/check_data.py`, which checks that `data.json` holds lessons 1 to 24 with three-column rows, that every `services.json` entry has a readable date, time and name, and that all 168 lesson days build and fit Telegram's message limit.
- **One settings file for the parish** (#33): `parish.json` holds the time zone and its name, the time of the daily lesson, the Sunday Orthros and Liturgy times, what the service book is called, the links to the course page and the bot, and the channel's first Monday. `send_lesson.py` and `bot.py` read it through `parish.py`, and the bot's button labels, the welcome and resume messages and the Sunday lesson are built from it. A copy for another parish edits that one file. With the file as it is, every message is the same as before. A value that cannot be read keeps its usual one with a warning, so a slip cannot stop the lessons, and `tools/check_data.py` reports it on the pull request.
- **The personal bot goes on after Week 24** (#85): the daily lesson keeps coming, each week following its Sunday, instead of turning off. **Done** works for any week up to the current one, **/progress** counts the 24 weeks of lessons and the Sunday weeks since on their own, and Open Week links the course page for weeks after 24. **/resume** and **/next** carry on past Week 24.
- **Rules for contributors** in `AGENTS.md`, `CLAUDE.md` and `CONTRIBUTING.md` (same text), so people and AI assistants working in the repo see them first: the source material in priority order (parish book, GOARCH Digital Chant Stand, GOARCH calendar, the curriculum) and where each lives in the repo, never altering source texts, the book's transliteration style, how a lesson is put together, and the repo rules. The contributor page gains matching "Source material" and "How a lesson is put together" sections, and the README points to the rules.
- **Feast add-ons on Telegram** (#30): the Christmas apolytikion, the Theophany apolytikion and the Akathist kontakion each go out once, a week before December 25, January 6 and the start of Great Lent, ahead of that day's lesson. The dates come from `churchcal.py`. The channel gets them, and so does everyone who has the bot's daily lesson on. In the 2026–27 year the days are December 18, December 30 and March 8.
- **A closing post for the channel** (#30): the day after Week 24 ends (May 17, 2027) the channel says the course is complete and links the bot, for going through it at one's own pace, and the course page. Until now it simply went quiet.
- The README, the how-to and the contributor page say the course goes on after Week 24, Sunday by Sunday, and where the hymns for those weeks live in `data.json` (#87).
- **December 2026 parish services** in `services.json`, from the parish calendar: St. Barbara (Dec 4) and St. Spyridon (Dec 12), Orthros 9:00 and Liturgy 10:00; Paraklesis Dec 9 and Dec 30, 10:00; Evening Vigil for St. Dionysios of Zakynthos (Dec 16, 6:00 PM); Vesperal Divine Liturgy of Christmas (Dec 24, 6:00 PM); the Nativity (Dec 25), Orthros 9:00 and Liturgy 10:00. The bot sends feast-day reminders 15 minutes before each.
- **Hear the Greek:** a speaker button on every line of Greek in the lessons, on each letter and letter pair in Lessons 1 and 2, and on both sides of every flashcard. It reads the printed text exactly as it stands, in the device's own Greek voice (modern Greek pronunciation, spoken, not chanted). If the device has no Greek voice, a note says how to add one on Android or Windows. The how-to mentions it. Study page mirrored to `docs/study/` (artifact version 1796273784-70fb).
- **Flashcards** on the study page (menu → Flashcards, and a button on This week): one row per card from the lessons as printed. Tap the card to turn it to the book's transliteration, the word-for-word gloss and the English (the book's English where the book prints the text), then answer Knew it or Again. Six boxes: every day, 2 days, 4 days, a week, 2 weeks, a month. Up to 8 new cards a day, none on Sunday, with a "learn more" option. Sets: My weeks so far, Alphabet and sounds, People's responses, Divine Liturgy Parts 1–3, Vespers and Orthros, and What changes (Weeks 22–24 and the feast add-ons). Each set shows a progress bar. Progress stays on the device.
- **Anki decks (optional)** in `docs/anki/`, built by `tools/build_anki.py` from `data.json`: the same sets, plus one file with all of them. Fixed note ids, so a re-downloaded deck updates cards and keeps progress. Listed on the printables page and the study page's Printables.
- **Flashcards with Anki** at [tjm1-1.github.io/liturgical-greek-bot/anki.html](https://tjm1-1.github.io/liturgical-greek-bot/anki.html): install, download, import, study, update, and optional AnkiWeb sync. No account needed. Linked from the how-to.
- **Own pace** on the study page: **Go at my own pace** makes the week move only when you tap **Next week** (or **Previous week**). **Follow the calendar instead** switches back from the week you reached.
- Bot commands **/next** (send the next lesson now), **/pause** (stop the daily lesson) and **/resume** (pick up at the first lesson not yet sent).

### Changed
- The audio test allows for the parish book's footnote asterisk, which is not read aloud, so the checks pass again.
- **Lesson 20, "Having beheld the Resurrection"** now follows the parish book, page 32, where it is printed in full: the Greek as printed (ἅγιον, with a comma; Σου, Σοῦ and Σὺ capitalized; πιστοὶ without a comma; Ἀνάστασιν and Αὐτοῦ capitalized) and the book's English. The book prints no transliteration for it, so the transliteration follows the book's style (Iisun, uk). The Anki decks with this card are rebuilt; the study page and the workbook follow when next refreshed.
- **Anki decks rebuilt** from the lessons with `tools/build_anki.py`: 48 cards carry the three restored notes about the book's own spellings, 43 cards have the book's transliteration, and the two cards whose Greek changed are replaced. Every other card keeps its id, so a re-downloaded deck updates in place and keeps its review history.
- **Heavy weeks evened out** (#35): whole cards moved to the week next to them. Weeks 8 to 14 now bring 23 to 32 new lines and Weeks 15 to 21 bring 34 to 43; before, Weeks 8 to 21 ran from 17 to 52. The Great Litany is shared by Weeks 8 and 9, "Only-begotten Son" opens Week 10, the Litany of Completion starts at the end of Week 11, the Peace opens Week 13, the offering opens Week 16 and the Sunday Communion hymn closes it, Gladsome Light closes Week 18, and the Magnificat and the start of the Praises close Week 20. No card's text changed, and the cards keep the order of the service. Each grammar note went with the card it draws on. Week titles, Curriculum at a glance, the milestones for Weeks 8 to 10 and the lesson numbers in cross-references follow the move. Flashcard and Anki progress is kept, because a card is known by its Greek text. The Anki decks are rebuilt so that 72 cards show their new lesson number. The study page and the workbook show the new weeks when they are next refreshed.
- The "Daily lessons on Telegram" card in the study page's About section spans both columns, and the About section no longer repeats the weekday schedule (it stays on Daily practice). Study page mirrored to `docs/study/` (artifact version 1796342499-f039).
- General text tidy-up across the docs and bot settings.
- **Book transcription copies refreshed** after the 32-word correction and the Creed fix (#46): the study page's copy `docs/study/liturgy.json` and the tracing sheets in `docs/printables/tracing/` now match `docs/tracing/liturgy.json`. The study page's `docs/study/data.json` also picks up the lesson-note changes from #47.
- The rules and the contributor page say where a correction goes: the book transcription is corrected in `docs/tracing/liturgy.json`, and the study page's copy in `docs/study/` follows when the page is next published. A change to the study page itself is proposed in an issue, because the page's original is not in the repo.
- The bot and daily-lesson schedules are saved again so GitHub registers them; until now neither had started a timed run. The bot runs at 2, 7, 12 … minutes past the hour, away from the busy top of the hour.
- The bot and daily-lesson workflows read `TG_TOKEN` from the `Telegram` environment, which only the `main` branch can use, so a workflow edited on another branch cannot reach the token. Forks that keep `TG_TOKEN` as a repository secret work as before.
- **The subscriber list no longer depends on the bot token** (#31). With a `STATE_KEY` secret the list is encrypted with a key made from it, so the token can be revoked and replaced without locking the list. A list saved with the token's key is opened once more with that key and saved again with the new one, so nobody has to tap Start again. With no `STATE_KEY` the bot works as before. If neither key opens the list, the run stops and says what to check, instead of ending in an error trace; nothing is deleted. The contributor guide and the README say to add `STATE_KEY`, and the guide's advice on `/revoke` now says when the list survives it.
- The personal bot runs every 5 minutes instead of every 15, so replies to Start, commands and taps come within about 5 minutes. The bot description, how-to, README, contributor guide and the study page's About say so. Study page mirrored to `docs/study/` (artifact version 1796268815-4e21).
- On Windows, the lesson preview (`send_lesson.py --dry`) and `test_churchcal.py` now run: the data files and Node's output are read as UTF-8, and the preview prints UTF-8. A preview with no date says how to add the time zone data Windows lacks. `requirements.txt` lists what the scripts need, and the README and contributor guide give the `py` commands.
- Nothing assumes a Nov 29, 2026 start any more. The study page's unused start constant is gone. "If you start the week of November 29, 2026" in Curriculum at a glance is now "Feasts in the 2026–27 church year", without "(your Week N)" labels. The channel's date in `send_lesson.py` is renamed `CHANNEL_START` and used only for the public channel. README and contributor guide updated.
- Study page mirrored to `docs/study/` (artifact version 1796267046-b177).
- **Work on Liturgical Greek** at [tjm1-1.github.io/liturgical-greek-bot/contribute.html](https://tjm1-1.github.io/liturgical-greek-bot/contribute.html): a contributor guide in the how-to style covering what each file does, forking and turning on Pages, running your own bot with a `TG_TOKEN` secret, editing lessons in `data.json`, the source-text and transliteration rules, and sending changes back by pull request. Linked from the README and the printables page.
- **How to use Liturgical Greek** at [tjm1-1.github.io/liturgical-greek-bot/how-to.html](https://tjm1-1.github.io/liturgical-greek-bot/how-to.html): one page, phone-friendly and printable on one letter sheet, with the six steps for a new learner: the Telegram bot, the study page (and adding it to an Android home screen), the start date, daily practice, printables, and Sunday services and livestream. Linked from the top of the printables page.
- **Study page copy** in `docs/study/`, served at [tjm1-1.github.io/liturgical-greek-bot/study/](https://tjm1-1.github.io/liturgical-greek-bot/study/): the published study page and its files exactly as they are live (artifact version 1796251488-452d, 2026-12-02). Each time the study page is published, the same version is committed here. The separate About page is no longer published; About lives inside the study page.
- **Printables site** at [tjm1-1.github.io/liturgical-greek-bot](https://tjm1-1.github.io/liturgical-greek-bot/), so downloads work for anyone with the study page link: the workbook (PDF and Word), ready-made tracing sheets for the whole Liturgy and for each of its 23 sections, and a copy of the tracing builder. Files live in `docs/`.
- **Progress that follows you:** each personal lesson from the bot has an Open Week link to that week on the study page and a Done ✓ button. Sundays bring a progress note ("done X of Y weeks") with catch-up links for weeks not marked done. /progress shows it any time. Finished weeks are stored encrypted with the rest; /stop deletes them.
- **Church calendar engine** (`churchcal.js` and `churchcal.py`): for any date in any year it gives Orthodox Pascha, the fixed great feasts, the Triodion, Great Lent, Holy Week and Pentecostarion days, named Sundays, the fasting level and the tone of the week. Replaces dates that only worked for 2026–27.
- The Saturday Telegram preview names the coming Sunday and its tone.
- The calendar names every Sunday of Luke and Matthew the way GOARCH does, including the Greek reordering of the Luke Sundays, and uses GOARCH's names for the fixed Sundays (e.g. "Sunday before Epiphany", "Sunday of the 7th Ecumenical Council"). Checked against 112 GOARCH Sundays from 2024 to 2028.
- Fasting follows GOARCH's calendar more closely: the stricter last part of the Nativity fast (from Dec 12), strict days that fall on a weekend become wine and oil, and the feasts that relax a Wednesday or Friday. Checked against every day of GOARCH's calendar from July to December 2027.
- **Personal lessons and livestream reminders** from @AnnunciationBot. Tap Start in a private chat with the bot and your own Week 1 begins (that day if it's a Monday, otherwise the next Monday), with each day's lesson at 8:56 AM Pacific. Buttons turn on or off the daily lesson, a reminder 15 minutes before Sunday Orthros (9:00) and Sunday Liturgy (10:00) with the livestream link, and feast-day reminders (times go in `services.json`). /stop deletes you. The bot keeps only the Telegram chat number, start date and choices, encrypted; no names, usernames, phone numbers or messages. Replies to taps can take up to about 15 minutes.
- **Printables** on the study page, under Reference: pick any sections of the Divine Liturgy (parish book pp. 3–34, in service order), choose whether to show English and transliteration, set the Greek size, font, trace style and color, preview the pages, then download a letter-size PDF to print. Built from the tracing samples below.

### Changed
- The README's privacy paragraph names everything the bot keeps: it now also lists the weeks marked done, the date of the last lesson and the pause date.
- The date typed into **Run workflow** for the daily lesson reaches the script through an environment variable, as GitHub advises for typed input.
- The study page's Printables section lists every download, and This week links there instead of having its own workbook buttons.
- The About page now lives only inside the study page (Reference > About this app) and describes Printables. The README links there instead of the separate About page.
- Three cards say again that an odd spelling in the transliteration is the parish book's own: Basilia with a B in Lesson 6 (page 26), "deithomon" in Lesson 8 (page 4) and "prophfiton" in Lesson 14 (page 18). The notes had been removed with the verification notes; the spellings themselves were kept.
- 23 words in the Chant Stand lessons (Lessons 7 and 18 to 24 and the add-ons, 51 places) now have the parish book's own transliteration, as the rule for words the book prints requires: for example Iisou, evlogitos, proskynisomen, imnos, gar and eneite. Each spelling was read from the book's page.
- Two Greek words in the lessons match the printed book: an acute in Lesson 16 ("Bowing the head", page 26) and a grave in Lesson 17 ("After Communion", page 33). Their recordings and Anki cards follow when the audio and decks are next built.

### Fixed
- **The channel gets its lesson once a day, at 8:56 AM Pacific or later** (#19), whatever starts the run. A timed run that GitHub starts before 8:56 sends nothing: on December 4 a late one posted the day's lesson at 1:03 AM. Once the day's lesson has gone out, no other run sends it again, whether it is GitHub's second timer line, a late timed run, an outside timer, a re-run, or **Run workflow** with the date left blank. A date typed into **Run workflow** is always sent, today's date included. Runs go one at a time, so two that start together cannot both post.
- **Workbook downloads:** the "Printable workbook" card on the study page's About section now links straight to the PDF and the Word file. Both files are refreshed to the current `data.json`: the feasts table no longer assumes a November 29 start, and three lesson notes name the parish book's own misprints ("deithomon", "prophfiton", "Basilia"). The fonts (Noto Serif, GFS Didot, Inter) are now properly embedded in the Word file. The unused encoded copy of the workbook (`docs/study/workbook-docx.b64.txt`) and the page's PDF copy are removed. Study page mirrored to `docs/study/` (artifact version 1796341851-1997).
- Every link to the study page now goes to the same copy, [tjm1-1.github.io/liturgical-greek-bot/study](https://tjm1-1.github.io/liturgical-greek-bot/study/): the bot's **Open Week**, **Catch up** and **Course page** links (`COURSE` in `send_lesson.py`), the README and the printables page footer. The how-to already pointed there. Before, the bot and the README opened a second copy, which keeps its own start date, week and flashcard progress.
- **Name guard runs on pull requests again** (#80). GitHub blocks `pull_request_target` in public repositories by default, so every pull request run of the guard ended in a startup failure. It now runs on `pull_request`. For a pull request from a branch of this repository it replaces the word as before; for one from a fork, which gets a read-only token, the check fails and says where the word is, to be edited by hand.
- The bot marks a lesson or a service reminder as sent only after Telegram has accepted it. One that fails is tried again on the next run, five minutes later, and a reminder goes again only to the people it failed for. Server errors from Telegram are retried the way network errors are.
- **/next no longer skips lessons** (#21). It sends the next lesson not yet sent. Before the 8:56 lesson that is today's own, and the 8:56 send then stays quiet. While the daily lesson is paused it carries on from the lesson where the pause began, and stays paused. The start date moves only when today's lesson has already gone out. The **Daily lesson** button now pauses and resumes the way /pause and /resume do, so switching lessons off and on again keeps the place in the course. A pause before Week 1 begins leaves the start on a Monday.
- A mistake in `services.json` no longer stops the lessons. An entry that cannot be read is skipped with a warning that names it, and so is a file that does not parse.
- **Matched to the parish book** (#95): the dismissal in Lesson 17 now gives the book's English, "Let us depart in peace. Let us pray to the Lord." (page 34), in place of "Let us go forth in peace."; the Sunday refrain in Lesson 9 keeps the asterisk the book prints before "Σῶσον ἡμᾶς" (page 6); and the workbook's "Τὰς κεφαλάς ἡμῶν" (page 26) and "τὸν λαὸν Σου" (page 33) now carry the book's accents. Changed in `data.json`, the study page (mirrored to `docs/study/`, artifact version 1796420639-b982), the workbook and the Anki decks. The voice skips the asterisk.
- **Weekend lessons follow the real weekend** (#29). Someone going at their own pace can be off the calendar week. The preview lesson now names the real next Sunday, whatever day it arrives on. The week's last lesson gives the service times only on a real Sunday; on any other day it says "On Sunday, follow along in the red book". Off the calendar week, lessons are headed by number ("Week 1 · Day 6") in place of a weekday. The channel and anyone on the calendar week get the same lessons as before.
- Service names in reminders are escaped, so a name with `&` or `<` in it cannot make Telegram reject the message. The reminder's clock time is formatted in a way that also works on Windows.
- `test_bot.py` checks the bot's scheduled sends with a stand-in for Telegram: `python3 test_bot.py`.
- The book transcription in `docs/tracing/liturgy.json` matches the printed parish book in 32 more words: 29 Greek words on pages 5 to 33 that had the usual accent, breathing, iota subscript or punctuation where the book prints something else, and the name Jesus in the transliteration on pages 19, 25 and 28, which the book spells with two i's. Articles 3 to 12 of the Creed now carry page 18. The lessons already had the printed forms. The copy in `docs/study/` changes when the study page is next published.
- The whole book transcription has now been read against the printed parish book, pages 3 to 34. 62 more words in `docs/tracing/liturgy.json` match the print: 46 accents, 11 breathings, 5 iota subscripts and one letter, on pages 5 to 33. Elided words use the same apostrophe character as the lessons (U+02BC in place of U+1FBF, 26 times). The copy in `docs/study/` changes when the study page is next published.
- **A text the voice answers with no sound is asked for again** (#79). `tools/build_audio.py` asks for the usual spelling twice, then gives the voice the same words with one-syllable words unaccented, the way modern Greek writes them, and then each of the two closed with a full stop. The run's log names the spelling a recording came from. The stored text and the file names do not change. `python3 test_build_audio.py` checks this with a stand-in for the voice, and runs on every pull request.
- **Recorded Greek: numbers are not read out, and three short words are no longer spelled out** (#64). Measuring every recording showed two faults. The voice read the "1." to "12." of the Creed and the "(3)" after a repeated line aloud. And it read an accented word made only of vowels letter by letter: the words for "you are", "whose" and "which", in 29 texts. `tools/build_audio.py` now leaves the numbers out of what the voice is given, and gives it those one-syllable words without the accent, which it reads as a sound. The stored text and the file names do not change. A recording is now made again only when the spelling of its own text has changed, so the next **Record Greek audio** run makes 46 texts again and leaves the other 1,475 alone.

## [0.8.0] - 2026-12-02

### Changed
- Every service-text card now matches the parish book exactly: Greek, transliteration and English as printed, starting with the Great Litany, the six requests and the Gospel cards. Petition numbers were dropped from the Great Litany to match the book.
- Lines the parish book doesn't print no longer carry a transliteration. The Telegram lesson skips the empty transliteration line for them.
- Lesson 2's consonant pairs give a plain sound for each: γχ is "ng as in 'sing', then the ch of 'loch'", with συγχαρητήρια (sinharitiria, congratulations) as the everyday example. γκ, μπ and ντ get English anchor words plus their plain g/b/d sound at the start of a word, and σ before voiced consonants is "z as in 'zoo'".

### Removed
- Verification notes and "matches the book" marks from the lesson data and the study page. Notes under texts now give only the parish book page and any real wording difference.

### Added
- **About this app** section at the bottom of the study page's sidebar.

## [0.7.0] - 2026-12-02

### Added
- Public repository with this changelog, a README, an MIT license for the code, a CC BY-SA 4.0 license for the lesson writing, and a `.gitignore` that keeps bot credentials and book scans out.
- "About this app" page: a one-screen overview of what the course is, who it's for and how the pieces fit together.

## [0.6.0] - 2026-12-02

### Changed
- Daily Telegram lessons now run from GitHub Actions in this repo instead of a Claude scheduled task, which had stopped firing. The bot token is stored as the encrypted `TG_TOKEN` repository secret.
- The schedule uses two timers, one for daylight time and one for standard time, so the post always lands at 8:56 AM Pacific.

### Added
- Manual resend: **Actions → Daily Greek lesson → Run workflow**, with an optional date to send a missed day.
- The workflow re-enables itself on every run so GitHub doesn't switch off the schedule after 60 quiet days.

### Fixed
- The missed Week 1 Tuesday lesson was resent to the channel.

## [0.5.1] - 2026-12-02

### Changed
- Lesson 2 gives a real English sound for every vowel pair: ει, οι and υι are "ee" as in "see"; αι is "e" as in "met"; αυ and ευ are "av/af" and "ev/ef".
- Lesson 1 does the same for ι, υ and ω.
- Applied to the study page, the workbook and the Telegram posts.

## [0.5.0] - 2026-12-01

### Added
- Handwriting tracing samples laid out like the parish book: Greek on the left, transliteration under each Greek line, English on the right, red speaker labels, dense text.
- Several rounds of revision settled the style: single-line dashed letters in light gray (not hollow outlines or solid gray), upper and lowercase, 16 pt Greek with 11 pt transliteration and English.
- Searchable PDF of the parish Liturgy book (book pages 3 to 34) for finding your place during the service. Kept private and not part of this repo.

## [0.4.1] - 2026-11-29

### Fixed
- Fonts are uniform across the study page. Only Greek words use the Greek font, at the same size in every table, note and grammar point.

## [0.4.0] - 2026-11-29

### Added
- Calendar strip at the top of the study page, based on the GOARCH calendar, with its fasting colors, symbols and saints. Tap a day for its fasting rule; arrows change the week.
- Next feast, Milestones and Sunday at church cards in one even row under the calendar.

### Changed
- Matched 51 Divine Liturgy texts to the parish book's Greek, transliteration and English, including the petitions for the President and the American people. Applied to the study page, workbook and Telegram lessons.
- Removed notes that described how the content was produced from the page, workbook and posts.

### Fixed
- The Show buttons now fully hide their column on desktop browsers.

## [0.3.0] - 2026-11-29

### Added
- Daily lesson posts to the public Telegram channel [t.me/LiturgicalGreek](https://t.me/LiturgicalGreek) through @AnnunciationBot. Monday to Thursday each carry a quarter of the week's new lines, Friday is a read-aloud review, Saturday previews Sunday, Sunday has no new cards.

### Changed
- Post time moved to 8:56 AM Pacific.

## [0.2.0] - 2026-11-29

### Added
- Printable Word workbook, one section per week, with tick boxes for each prayer and each day. Downloadable from the study page.

## [0.1.0] - 2026-11-29

### Added
- Study page for the 24-week course. Opens on the current week and shows each prayer line by line with Greek, transliteration, word-for-word gloss and English. Each column can be hidden for self-quizzing. Milestone ticks save in the browser.
- Transliteration rewritten to follow the parish book's style (ου = u, χ = h, γ = gh, αι = e) instead of the original course's "sounds like" scheme.
- Course aligned to the Greek Orthodox Archdiocese of America calendar: New calendar for fixed feasts, Orthodox Paschalion for Pascha (May 2, 2027).
