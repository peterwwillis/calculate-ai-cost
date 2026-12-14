.PHONY: calculate reports wizard test

calculate:
	python3 scripts/calculate.py

reports: subscription_vs_api_comparison.csv
	python3 scripts/make_reports.py

wizard: subscription_vs_api_comparison.csv
	python3 scripts/make_wizard.py

test:
	cd scripts && python -m unittest -v
