.PHONY: calculate reports test

calculate:
	python3 scripts/calculate.py

reports: subscription_vs_api_comparison.csv
	python3 scripts/make_reports.py

test:
	cd scripts && python -m unittest -v
