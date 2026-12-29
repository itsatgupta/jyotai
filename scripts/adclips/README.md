# Ad clips

Records five short vertical clips (1080 x 1920, H.264, 30 fps, no sound) of the live site for social posts.

```sh
CHROME_PATH=/path/to/chrome-headless-shell node scripts/adclips/record.mjs            # all five
CHROME_PATH=/path/to/chrome-headless-shell node scripts/adclips/record.mjs --only 3,5 # some of them
```

Needs Playwright in `apps/web/node_modules`, `ffmpeg` and `ffprobe`. Each clip comes with a still (`.png`, taken from the
finished video) and a report (`.json`) in `scripts/adclips/out/`, which git ignores: videos stay out of the repository.

- The birth is invented ("Sample"). Consultation and feedback links are never tapped.
- Answers are the site's own, unedited. The only thing added to the picture is the ring that marks a tap.
- Waits for the network are cut out, so an answer seems to come at once.
- A clip fails if a loading text is in it, if the browser's frames are not 1080 x 1920 (the text would be scaled), if a
  scroll stands still for over 0.1 s, if its length is outside 8 to 20 s, or if the site reports an error.
