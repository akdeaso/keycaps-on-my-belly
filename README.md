# The Keycaps Stuck to My Belly Are Circumstantial

[![make.fun](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7?utm_source=github&utm_medium=readme&utm_campaign=u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)
[![rank](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/akdeaso/keycaps-on-my-belly/rank.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7?utm_source=github&utm_medium=readme&utm_campaign=u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)
[![reward](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/akdeaso/keycaps-on-my-belly/reward.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7?utm_source=github&utm_medium=readme&utm_campaign=u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)

Entry for the [make.fun](https://make.fun) bounty
[Deny Everything: The Cat on the Keyboard](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7?utm_source=github&utm_medium=readme&utm_campaign=u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7):
one caption-free funny image of a cat caught on the keyboard, denying
everything.

## The picture

A chubby orange tabby sprawls belly-down across the keyboard, staring
into the camera with huge innocent eyes. One paw is planted on the
Enter key; the other is raised toward the viewer — wasn't me. Loose
keycaps are stuck in its fur, matching the empty switches under its
belly, and the monitor behind glows with gibberish under a
sent-envelope icon. The evidence is circumstantial. The cat insists.

## How it works

`main.py` (Python standard library only) validates the shipped
`entry.jpg` — a whole JPEG from its SOI marker to its EOI marker, at
most 1 MiB, with dimensions read from the JPEG start-of-frame segment
and capped at 1024x1024 — then publishes those exact bytes atomically
(staged in a temporary file, then moved into place with `os.replace`)
as `$MAKEFUN_OUTPUT_DIR/entry.png`, falling back to
`/output/entry.png`. The image is never re-encoded, so the output is
deterministic: every run writes byte-identical content.

## Run it

```sh
MAKEFUN_OUTPUT_DIR=/tmp/out python3 main.py
ls -l /tmp/out/entry.png
```
