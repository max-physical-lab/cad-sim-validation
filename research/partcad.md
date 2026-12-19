# PartCAD / MuJoCo evaluation

PartCAD commit `a125da9ec11a4515924bf65035a707a53bd50a72`, MuJoCo plugin commit `a7ab579005e751ad89fb18d85376ceaed75e7b26`, MuJoCo 3.17.0.

Official upstream `test_export_joints.py` passed all 69 tests under jobdesk task 36558. These tests replace all CAD geometry with a test cube. They evaluate joint types, placement mapping, physics examples and gear/screw equality, not actual STEP import or Stewart loop closure. Test command from a checkout of the plugin at the commit above:

```sh
jobdesk run --why 'PartCAD upstream joint export tests' -- uv run --python 3.13 --no-project --with pytest --with pyyaml --with 'partcad @ git+https://github.com/partcad/partcad@a125da9ec11a4515924bf65035a707a53bd50a72' --with mujoco==3.17.0 pytest -q test_export_joints.py
```

The exporter documents an assembly **tree** as its input. We did not establish that it can export a geometric Stewart loop as site-to-site equality constraints. Its screw and mimic equality statements couple joint values and do not establish closed-loop support.

A separate actual STEP experiment uses hw-assets `library:bearing-608zz-vendor`, SHA-256 `f53a9e8405db534d556e2a84edc5add2b756d9ccc025d60a147b025f6cf71a4f`. It uses the existing checkout only, with no model copied into this repository. The default PartCAD sandbox attempted micromamba and failed due to a missing Homebrew simdjson shared library. A retry using an isolated uv environment and `--python-sandbox none` also failed: PartCAD still invoked its conda sandbox, which uses the broken micromamba installation. No real STEP integration with hw-console or closed loop is claimed by the 69 tests.

References: https://github.com/partcad/partcad-sim-mujoco and https://partcad.readthedocs.io/en/latest/config_assemblies.html

An isolated daemon in a separate state directory also fell back to conda despite the CLI `--python-sandbox none` option (jobdesk 36595). Passing `--python-sandbox venv` in another isolated state had the same result (36617). An additional attempt sets `PC_PYTHON_SANDBOX=venv` in the environment inherited by the daemon (36628); it was queued at the time this report was written. These attempts do not establish which internal configuration overrides the CLI flag, and no system package was modified.
