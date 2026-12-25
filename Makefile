PYTHON ?= python3
HP := lab-kit/4-yassine-honeypot
DET := lab-kit/3-youssef-detection
export PYTHONDONTWRITEBYTECODE := 1

.PHONY: help check test docs analyze honeypot
help:
	@echo 'make check     Run local tests and documentation checks'
	@echo 'make analyze   Write sample reports to results/'
	@echo 'make honeypot  Start the loopback demo (Ctrl+C to stop)'
check: test docs
test:
	$(PYTHON) -m unittest discover -s tests -v
docs:
	$(PYTHON) tests/check_links.py
analyze:
	$(PYTHON) $(DET)/log_analyzer.py $(DET)/sample_events.json --out results
honeypot:
	$(PYTHON) $(HP)/honeypot.py --dev --log results/events.json
