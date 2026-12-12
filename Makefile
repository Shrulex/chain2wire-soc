.PHONY: test bench-validate run-ingestion compose-config up down clean-volumes generate-pcap zeek-offline

test:
	python -m pytest -q

bench-validate:
	python -m lab.chain2wire_bench.validate

run-ingestion:
	uvicorn services.ingestion.main:app --host 127.0.0.1 --port 8001 --reload --no-access-log

compose-config:
	docker compose --profile full-lab config --quiet
	docker compose --profile zeek-offline config --quiet

up:
	docker compose --profile full-lab up -d --wait

# Preserve named volumes. Use clean-volumes only when data deletion is intentional.
down:
	docker compose --profile full-lab down

clean-volumes:
	docker compose --profile full-lab down -v

generate-pcap:
	python -m lab.chain2wire_bench.generate_pcap

zeek-offline:
	docker compose --profile zeek-offline run --rm zeek-sensor
