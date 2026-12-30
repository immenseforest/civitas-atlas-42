# Interaction and accessibility review

## Reproduce the checks

From this checkout, install the locked development dependencies and browser assets as shown in the root README. Run the following commands without setting `CIVITAS_LIVE`. The scripts start and stop their own loopback services through `run.sh`. Leave ports 8976 and 8979 free.

```sh
.venv/bin/python scripts/browser.py
.venv/bin/python scripts/ux_review.py
```

The first script regenerates the seven local workspace screenshots in `artifacts/`. The second regenerates four UX screenshots and measures the colors in those images, the seven workspace screenshots and any available `web-studio.png`, `web-patterns.png` and `web-mobile.png` screenshots. Regenerate the public images before the color check when testing a new public build.

## Results

| Workflow | Observed behavior |
| --- | --- |
| Coverage and history | The initial GDP per capita and Gini comparison includes 57 of 75 possible country-years. Common coverage reduces that to 27. Undo and redo reproduce both counts. |
| Profile to group | Keyboard search for AUS opens a single Australian profile. Compare restores the original three countries. Changing from a Canadian profile to a Canada–Australia group also works. |
| Mix and scan | Applying a positive lag shifts B later. Selecting a recipe, following a ranked result and opening evidence moves focus to the corresponding section. |
| Story and replay | A saved study reopens from Reports after a reload. The browser download contains a release reference and source evidence. Its replay verifies input hashes and compares recomputed results with the exported result. The test checks the three executable files against the checkout before invoking the Python replay in a temporary directory. |
| Charts and documents | Trend, scatter, bars, heatmap, map and table render. The law search returns the official Corner Post link on PDF page 7. A separate test pins a statute and checks its ID in the downloaded manifest. |
| Keyboard | The skip link, mode controls, country picker, lag selector, field list, candidate and evidence section are reachable using the keyboard. Tab and Shift+Tab follow document order. |
| Tooltip | The focus ring remains visible with help open. A pointer can move into the tooltip without closing it. Escape dismisses help inside a dialog, then a second Escape closes that dialog. Touch users can choose the top-bar question mark before tapping a control to read its explanation without running it. |
| Touch layout | At viewport widths of 320, 340, 390 and 768 CSS pixels, visible buttons, selects and checkbox labels in the tested comparison, mix, patterns and field-picker states measure at least 44 × 44 CSS pixels. Wide tables scroll independently. |
| Zoom reflow | A 720 × 450 viewport at device scale factor 2 models a 1440 × 900 display at 200% zoom. Tested panels fit the viewport without horizontal page scrolling. |
| Automated accessibility | The local browser suite checks axe rules tagged WCAG 2.0 and 2.1 A / AA on selected screens. The run returned zero violations for those checks. |

## What changed

The previous test assumed the group editor was visible in the single-country profile. The corrected flow deliberately switches into Compare before editing the group. Small-screen controls now have larger targets, with chart controls in two rows on narrow phones. Help remains in the dialog layer when the dialog is open. Chart data and method notes remain accessible through tables and text.

## Color audit and limits

The screenshot check counts pixels with a hue from 155° through 195°, saturation at least 30% and the strongest RGB channel at least 70 out of 255. The reviewed screenshots showed zero matches. This check targets visible teal, turquoise and cyan. It only covers the rendered states and does not measure all possible colors or determine perceptual accessibility.

Chromium was run headless. The tests do not establish WCAG conformance or replace checks on physical touch devices, with screen readers, browser menu zoom or other browser engines. The review used bundled data and made no live provider requests.

## Evidence

- [Keyboard focus](../artifacts/ux-focus.png) and [hover inside the dialog](../artifacts/ux-modal-hover.png)
- [320px touch controls](../artifacts/ux-touch.png) and [200% equivalent reflow](../artifacts/ux-zoom.png)
- [Workspace](../artifacts/studio.png), [mix](../artifacts/mix.png) and [patterns](../artifacts/patterns.png)

