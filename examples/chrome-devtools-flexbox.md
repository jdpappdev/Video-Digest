# Sample digest · CSS Flexbox debugging in Chrome DevTools

[Video by Chrome for Developers](https://www.youtube.com/watch?v=J5n2aS37rpE) · Reported duration 3:56 · English captions

**Takeaway.** Use the Flexbox editor to experiment with alignment, the overlay to see how the layout changes, and the Layout pane to find other flex containers on the page.

| Time | Practical step |
| --- | --- |
| [0:09](https://www.youtube.com/watch?v=J5n2aS37rpE&t=9s) | Select the container and add `display: flex` in Styles. Open the Flexbox editor next to the declaration. In the tutorial’s row layout, `justify-content: center` and `align-items: center` center the text on both axes. |
| [0:50](https://www.youtube.com/watch?v=J5n2aS37rpE&t=50s) | Click the `flex` badge next to the container in the DOM tree. Try `justify-content: space-evenly` and use the overlay to follow the spacing. |
| [1:41](https://www.youtube.com/watch?v=J5n2aS37rpE&t=101s) | Switch `flex-direction` to `column`. The overlay and editor icons follow the new direction. Try `justify-content: space-between` to spread the items along the column. |
| [2:15](https://www.youtube.com/watch?v=J5n2aS37rpE&t=135s) | Edit a property directly in Styles. Its dropdown also shows icons that reflect the current direction. |
| [2:30](https://www.youtube.com/watch?v=J5n2aS37rpE&t=150s) | Open **Layout → Flexbox** to list the page’s flex containers. Use its controls to toggle an overlay, change its color, or jump to the container in the DOM tree. |
| [3:09](https://www.youtube.com/watch?v=J5n2aS37rpE&t=189s) | To hide the badges, right-click an element in the DOM tree, open **Badge settings**, and uncheck **flex**. |

## Evidence and gaps

This edited example draws on 94 English caption segments from an actual Video Digest extraction. The caption track spans **0:03.4–3:47.6**, with a **0.3-second timing gap at 3:26.5**. The opening and ending outside that range are unverified. The review used captions only, so the precise screen state and the links shown during the closing remarks remain unverified.

These notes paraphrase the tutorial. The original captions and generated evidence stay out of the repository.

[Back to Video Digest](../README.md)
