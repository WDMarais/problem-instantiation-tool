# Next deploy: what to check

What still needs a look once it is live; the lines marked "not yet deployed" wait for
the next deploy. Delete the lines as they are checked, and the file when it's empty.

## Look at, on the phone

- **Question dropdown** (7edb1b3): a paper's tabs are one "Question N" dropdown, and
  picking "Memo" jumps to the memo.
- **Print in Facebook's browser** (e402b31): open a link from Messenger and tap Print; it
  says how to open the page in a browser that prints, instead of doing nothing.
- **Memo later** (e0273f2, 7417530): in Hand out a class, untick the memo box; the paper
  links end `&memo=0` and open with no memo; "Copy memo list, for later" gives
  `&memo=only` links that open the memo alone, titled "#NNNN memo".
- **Hand-out panel** (e0273f2): it fits the phone's width and isn't cut off at the left.
- **Link preview** (e925131): pasting the site into WhatsApp shows "Gr 12 NSC Maths
  Papers - new numbers + memo every time" without the cut eating the point.
- **Pitch** (26d90aa): the masthead says a class is handed out, not printed.
- **Linked fonts** (720fc78): the maths looks as before, on the phone and in a printed
  PDF, and Next loads a new variant noticeably faster. (Size and caching checked live
  2026-10-08: a paper is 55 KB over the wire, was 327 KB.)
- **Names on the hand-out list** (ff959c3; checked on PC, phone still to look at): in Hand out a class, "Add names", paste a few names;
  the count follows the list, each line reads `Name — #NNNN — link`, the memo list too,
  and clearing the names brings back the typed count.
