ROOT := $(abspath ..)
HERE := $(CURDIR)

.PHONY: cad model verify
cad:
	"$(ROOT)/pipeline/hwparts" make bearing -p designation=608 --out "$(HERE)/components"
	khana run cad.py

model:
	uv run --project "$(ROOT)" python view.py

verify:
	uv run --project "$(ROOT)" python verify.py
	uv run --project "$(ROOT)" python verify_mapping.py
