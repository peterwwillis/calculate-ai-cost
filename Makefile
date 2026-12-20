.PHONY: all calculate reports wizard docs test test-browser clean

# Everything the repo publishes, in dependency order: the master CSV, then the
# reports and the wizard payload derived from it, then the generated docs.
all: calculate reports wizard docs

calculate:
	python3 scripts/calculate.py

reports: subscription_vs_api_comparison.csv
	python3 scripts/make_reports.py

wizard: subscription_vs_api_comparison.csv
	python3 scripts/make_wizard.py

docs:
	python3 scripts/make_docs.py

test:
	cd scripts && python -m unittest -v

# The picker tested in a real browser, against wizard/DESIGN.md. Needs
# agent-browser (Chrome) and Xvfb on PATH; the suite starts its own hidden
# Xvfb display so no window ever opens on the user's desktop. Runs separately
# so a missing browser does not block the data checks.
test-browser:
	cd scripts && python -m unittest test_wizard_browser -v

clean:
	rm -f subscription_vs_api_comparison.csv
	rm -f reports/*.csv
