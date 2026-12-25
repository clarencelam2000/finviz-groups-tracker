## 2026-12-25 — Today stays still while Live edges loads (EDGE-BOARD fix)

- Found while merging #726: the list sits above the market tape and landed after it, pushing the page down mid-drag.
- `renderTodayEdges` holds the height the section last had on the device (1300 px on a first visit) until the file and the market state are in; a refresh keeps the old list up; a missing file gives the place back.
- Browser test: the tape top does not move when the file lands.
