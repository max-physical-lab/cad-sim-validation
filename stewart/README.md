# Six telescopic legs

Run `./lab run stewart` at the repository root. The platform is a free body with
six site-to-site constraints. The 24 scalar joints of the view tree encode its
simulated pose and six legs. The six generated 608 bearings are visual references.
Check 13 bodies across 21 snapshots, a deliberately displaced constraint, and
seven positions per leg within ±3 mm. The sweep tests one leg at a time.
No full six-axis workspace or manufacturing clearance is certified. Gravity
is disabled to isolate closure error. Masses and gains are assumed. This model
does not represent the production rotary-drive platform or its firmware.
