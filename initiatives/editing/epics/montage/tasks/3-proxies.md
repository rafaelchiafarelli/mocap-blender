## 3. Proxies for slow clips

- **Status:** planned (2026-12-07); only if the spike (film-files task 1,
  item 5) shows the preview is too slow.
- **Depends on:** film-files task 1.
- **Contract:**
  - Delivers: render a clip's stretch to a video in the film root and show it
    in the clip's place while the clip keeps its scene, camera and range
    (how: from the spike, item 6); a command to drop the proxy.
- **Tests:** headless render of a tiny clip; the clip still edits.
