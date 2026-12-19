ROOT := $(abspath ..)
HERE := $(CURDIR)

.PHONY: cad model verify
cad:
	"$(ROOT)/pipeline/hwparts" make bearing -p designation=608zz --out "$(HERE)/vendor"
	khana run build.py

model:
	khana run generate.py

verify:
	khana check assembly.py
	khana run sweep.py
	uv run --project "$(ROOT)" python verify.py
