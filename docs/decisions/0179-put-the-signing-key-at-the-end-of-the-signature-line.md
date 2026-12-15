# 179. Put the signing key at the end of the Signature line

Accepted on 2026-12-15. It changes where the key goes on the commit panel's Signature line from [decision 109](0109-keep-the-signature-line-in-place-and-let-checking-be-turned-off.md), which still holds otherwise.

## Context

Decision 109 gave the Signature line two lines that are there from the start: a mark and a few words, then the key on a line of its own. A key put after the words would have moved when git answered, because `Signed with OpenPGP` becomes `Valid OpenPGP signature`, which is longer. The words were also cut to fit the panel's default width, 320 points, which leaves no room beside them.

The commit panel can be much wider since [decision 176](0176-a-row-in-history-for-every-busy-worktree-in-place-of-the-tabs.md) took the refs panel away. At 722 points, a 16-digit OpenPGP key ID sat alone on a second line under words that took a third of the width.

## Decision

**The key ends the words' line, at its right edge, when the line has room for the longest of the words and an OpenPGP key's 16 digits.** Otherwise it's on a line of its own under the words, as before. Only the line's width decides which. The words don't, so the check's answer still changes only the mark, the color and the words. The key doesn't either, so it can arrive after the commit shows, as an X.509 key does with the check, and an SSH key's fingerprint doesn't need more room than an OpenPGP key's ID.

**A longer key is cut in the middle** to the room that's left, as an SSH key's `SHA256:` fingerprint usually is. Its tooltip and the chevron's menu have all of it.

**Trust This Key… comes just before the key.** It takes the key's room rather than the words', since the words say why it's there.

## Consequences

- At the default width the line looks as it did, on two lines. It's one line when the words and the key have 352 points between them, in a commit panel about 450 points wide, and the Parent line moves up a line.
- Beside the key, the words keep the room of the longest ones that don't name anyone. A good signature from someone other than the committer, as in `Valid signature from Alex Kim`, can be cut short there, with its words in the tooltip.
