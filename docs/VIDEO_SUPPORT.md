# Video support

Every current lesson has a **Watch this explanation** card between the written
material and practice. The 69 eligible lesson references use 35 source videos. Bro Code is
preferred for Python, SQL, NumPy, pandas and Matplotlib; specialist creators
support statistics, ML, operations and professional context.

Each card credits its creator, identifies a suggested segment, explains the
concept to watch for, and gives an original Academy practice prompt. A
compatibility note distinguishes desktop libraries from the constrained runner,
MySQL from SQLite, guided portfolio work from independent evidence, and broad
context from the lesson's detailed requirements. Some advanced lessons use a
conceptual overview; the card explicitly states that the written lesson supplies
the specific evidence-record method.

**Watch here** loads a YouTube privacy-enhanced iframe on demand. No YouTube
requests, thumbnails or scripts are loaded until the learner chooses to watch.
The player starts at the saved bookmark or selected chapter without autoplay.
**Open on YouTube** provides a fallback and follows the saved bookmark. Video
files remain hosted by YouTube; the Academy stores references and original notes.
No YouTube API key, Google Cloud project, new Python package or paid API is used.

The optional IFrame Player API connects only after Watch is selected. When its
player connects, actual playback position is saved approximately every ten
seconds, on pause, on tab hiding and on leaving the lesson. A manual timestamp
field remains available. **Mark watched** is a personal study marker, not proof of
attendance or mastery. Neither watching nor bookmarking completes a lesson,
answers an exercise, passes an assessment or issues a certificate.

Video notes are stored in SQLite `video_progress` (schema 18). They travel with
the existing database snapshots, local/Cloudflare sync and portable backups.
Disconnected browser saves are queued in local storage and retried on reconnect
or the next lesson visit. The existing conflict flow preserves both copies if
the PC and Cloudflare were independently changed.

Streaming needs internet. The installed PC app continues serving its written
lessons, practice, timestamps and notes offline. YouTube availability, bandwidth,
regional restrictions and creator embedding settings remain external factors;
the Open on YouTube link and written lesson remain available when embedding fails.

## Sources and maintenance

`content/videos/catalog.json` is the source of truth. Its validator checks exact
lesson coverage, unique references, video IDs, chapter bounds, focus, practice
guidance and provenance. Startup and the offline release gate validate it.
Changing that content changes the curriculum digest, so both app copies must be
updated before syncing.

`docs/VIDEO_COVERAGE.md` lists the mappings. `docs/VIDEO_SOURCE_CHECKS.json` records
the YouTube oEmbed identity/title readback for the selected source videos (including the two Analytics additions).
Creator descriptions, published chapter lists and the official StatQuest video
index informed the mappings. These checks establish metadata and topic fit; they
are not a claim that all videos were watched end to end, that each covers every
lesson objective, or that availability is continuously monitored.

Implementation references:

- [YouTube embedded players](https://developers.google.com/youtube/player_parameters)
- [YouTube IFrame Player API](https://developers.google.com/youtube/iframe_api_reference)
- [StatQuest's original video index](https://statquest.org/video_index.html)

The iframe explicitly sends an origin referrer for player identification and
retains visible YouTube controls. MBANI's locked artwork is unchanged.

## Interface previews

These screenshots use isolated QA bookmarks.

![Desktop video card](previews/video-support-desktop.png)

![Phone video card](previews/video-support-mobile.png)

## Learning path context

Data Science and Analytics show eligible references. AI-only lessons have no video assignment; shared lessons return an empty video list in AI context. Existing video IDs and bookmarks are preserved. The AI research register can link to creator material, but AI lesson pages contain no video player.
