# 2026-12-08: Presentation video link in the final report

- **Requested by:** thanh
- **Branch / PR:** claude/project-thread-te1xqu

## What was asked

Add the group's final presentation video (https://youtu.be/inPps1OMYFo) to the final report.

## What was done

- `report/final/sections/cover-page.tex`: a clickable "Presentation video" line under "Final report --- Group 3".
- Rebuilt with `latexmk` (88 pages, as before). Text diff against the previous PDF shows only the new line.

## Open items / to check by a human

- Check that the video is public or unlisted, so the lecturer can open it.
