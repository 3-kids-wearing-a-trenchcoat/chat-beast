# 0022. The overlay covers the whole stream, with the beast placed on it

**Status:** Accepted (2026-12-21).

## Context

So far, the beast's image fills the overlay page, and the streamer sizes and places it in OBS. The beast should later be
able to move around the screen: to waypoints the streamer defines, or wandering by itself. It can't leave its page, so a
page that's only as large as the beast leaves no room to move.

## Decision

1. **The overlay is a transparent page meant to cover the whole stream**, added to OBS as a Browser Source as large as
   the stream's canvas. The beast is drawn somewhere on it.
2. **The beast's size and position are part of its config**, in an optional `placement` field:
   ```json
   "placement": { "height_percent": 35, "x_percent": 100, "y_percent": 100 }
   ```
3. **The height is a percentage of the page's height**, and the width follows from the image, so a beast looks the same
   at every stream resolution.
4. **The position goes from 0, the left or top edge, to 100, the right or bottom edge**, with the whole beast inside the
   page. The corners stay the corners when the size changes.
5. **By default, the beast stands in the bottom right corner**, at 35% of the page's height.
6. **At a height of 100%, the beast fills the page.** That suits streamers who'd rather place it in OBS, for example at a
   different spot in each scene.
7. **The server sends the placement with the images**, and the overlay only draws it. Every open page, such as OBS and
   the admin preview, therefore shows the same.
8. **The admin preview shows the beast close up**, with a switch to show the whole screen.

Rejected:

* **A page as large as the beast, moved by OBS:** the position would belong to the bot or to OBS, movement would need
  plugins there, and it couldn't be part of a beast pack.
* **Positions in pixels:** they'd have to be changed for every stream resolution.
* **A separate "fill the page" setting:** a height of 100% already does it.

## Consequences

* Streamers can't drag the beast in OBS, so the admin GUI must make placing it easy.
* The beast is in the same spot in every scene, unless the streamer fills the page and places it in OBS.
* Existing files stay valid, so the format's version doesn't change, but their beasts move to the bottom right corner.
* OBS draws a full-screen page. What that costs must be measured in OBS.
* Waypoints can use the same coordinates. For wandering, the server must pick the destinations, or each open page would
  show the beast somewhere else.
