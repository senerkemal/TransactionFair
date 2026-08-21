# Fair Analytics – Data Engineering Assessment

## Overview

This repository contains a production-style solution for a credit card fraud detection feature engineering task. The goal is to generate a transaction-level historical feature dataset that is valid for model training and deployment while strictly preserving point-in-time integrity.

The central challenge is not only to compute useful historical behavior features, but to do so without introducing future leakage. In fraud detection, a feature is only valid if it reflects information available at the exact time a transaction is scored. This project explicitly enforces that requirement.

## Business Context

Credit card fraud detection models rely on behavioral signals such as:
- recent spending intensity,
- transaction approval and decline patterns,
- customer-level temporal activity,
- deviations from a customer’s historical behavior.

However, if features are computed using information from the future or using non-causal logic, the model may appear highly predictive during offline evaluation while failing in production. This repository addresses that issue by building a historical feature set aligned to the event timestamp.

## Technology Stack

- Python 3.8+
- DuckDB for SQL-based analytical processing over CSV files
- pandas for lightweight orchestration and data handling
- CSV-based source data for a self-contained, reproducible assessment

DuckDB was selected because it enables fast, SQL-first feature engineering directly on flat files without the overhead of provisioning a traditional relational database.

## Repository Structure

```text
fair-analytics-assessment/
├── data/
│   ├── cards.csv
│   ├── customers.csv
│   ├── fraud_labels.csv
│   ├── merchant_categories.csv
│   ├── merchants.csv
│   └── transactions.csv
├── output/
│   └── historical_features.csv
├── sql/
│   ├── 01_data_cleaning.sql
│   └── 02_feature_generation.sql
├── src/
│   └── pipeline.py
├── README.md
├── presentation.md
├── requirements.txt
└── .gitignore
```

## Objective

The pipeline performs the following steps:

1. Loads raw card, customer, merchant, and transaction data.
2. Applies data quality controls and referential integrity checks.
3. Deduplicates stale records and removes invalid transaction amounts.
4. Computes historical features using strict point-in-time logic.
5. Exports the final feature dataset to the output folder for downstream modeling.

## Setup and Execution

### 1. Clone the repository

```bash
git clone <repository-url>
cd fair-analytics-assessment
```

### 2. Prepare the input data

Place the supplied CSV files in the data/ directory:
- transactions.csv
- cards.csv
- customers.csv
- merchants.csv
- merchant_categories.csv
- fraud_labels.csv

### 3. Create a virtual environment and install dependencies

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 4. Run the pipeline

```bash
python src/pipeline.py
```

This will:
- validate and clean the raw data,
- generate historical features,
- save the final output as output/historical_features.csv.

---

## Part 1 — Data Understanding and Quality Controls

During exploratory analysis, several data quality issues were identified in the synthetic datasets. The following controls were implemented to produce a clean and reliable analytical base.

### 1. Duplicate transaction records

Issue: The transactions table contained repeated rows for the same transaction identifier.

Resolution:
- A deduplication step was applied using row-level ranking logic.
- The latest available record per transaction_id was retained based on ingestion_time.
- Earlier duplicates were dropped to avoid double counting and inconsistent feature generation.

### 2. Invalid transaction amounts

Issue: Negative and null values were present in the transaction_amount field.

Resolution:
- Records with transaction_amount <= 0 or NULL were removed.
- This prevents invalid or reversed entries from inflating customer behavior metrics.

### 3. Referential integrity gaps

Issue: Some transactions did not have a valid relationship to a card or customer record.

Resolution:
- An inner join was used against the cards dataset to ensure only valid customer-linked transactions were retained.
- Orphan transactions were excluded to maintain sound feature logic and avoid misattribution.

These rules create a defensible staging layer before any model-related feature engineering begins.

---

## Part 2 — Historical Feature Dataset

The output dataset is designed to represent the customer state leading up to each transaction, not including the current event itself. This is the core requirement for reducing leakage in fraud detection systems.

### Feature objective

The model needs transaction-level features such as:
- approved spend in the last 3 hours,
- declined transactions in the last hour,
- recent transaction count by customer,
- recency of activity,
- customer-level behavioral baselines.

These features are intended to reflect risk-relevant patterns available at the time of the transaction.

### Point-in-time correctness

A standard window function can unintentionally include the current row in its own aggregation. That would create a temporal leak because the model would know information from the same event being scored.

To avoid this, the feature logic uses a self-join pattern with a strict inequality condition:

- t2.event_time < t1.event_time

This guarantees that:
- the current transaction is never included in its own feature calculation,
- historical activity is measured only from data that occurred earlier,
- simultaneous events with identical timestamps do not contaminate each other.

This is critical in real-time fraud systems, where even small leakage patterns can materially distort model performance.

### Feature generation logic

The pipeline calculates features based on customer history prior to each transaction:
- recent approval volume,
- recent decline volume,
- cumulative spend over rolling time windows,
- recency-based activity signals,
- baseline behavioral patterns for the customer.

The final output is a flattened historical feature table suitable for model training and backtesting.

---

## Output

The generated dataset is saved to:

```text
output/historical_features.csv
```

Each row represents a transaction enriched with historical features that are valid as of that transaction’s timestamp. This output supports offline model training, validation, and later real-time feature alignment.

---

## Assumptions and Scope

This assessment focuses on:
- offline feature generation,
- transaction-level point-in-time correctness,
- data quality enforcement,
- reproducibility using local CSV files.

It is intentionally designed to be lightweight and interpretable, without requiring a distributed real-time stack for the initial implementation.

---

## Notes on Real-Time Scalability

The same logic can be extended to a streaming architecture for online inference. In a production fraud system, the offline feature logic should match the online feature definitions as closely as possible to avoid training-serving skew. A practical real-time design would use:
- Kafka for event ingestion,
- Flink for stateful stream processing,
- Redis for online feature serving,
- a model API for real-time scoring.

For the detailed real-time architecture design, see the companion document in the repository.

---

## Summary

This project demonstrates a disciplined approach to feature engineering in a fraud detection context:
- clean data,
- causal temporal logic,
- reproducible SQL-based transformations,
- feature outputs that respect the timeline of the event.

That is the difference between a feature set that looks promising in a notebook and one that is actually trustworthy in production.

---

## Part 3 — Real-Time Design Architecture (On-Premise Approach)

This section outlines a production-oriented architecture for calculating point-in-time features during real-time scoring. Given the strict privacy and regulatory expectations common in the banking sector, this design is based entirely on open-source technologies that can run on-premise.

### 1. Event ingestion, stream processing, online feature storage, and model serving

- Event Ingestion: Apache Kafka
  - Kafka serves as the central ingestion layer for high-volume transaction events.
  - It decouples upstream systems from downstream scoring and analytics workloads.

- Stream Processing: Apache Flink
  - Flink is used for stateful, low-latency feature computation over streaming transaction data.
  - Rolling window aggregations such as recent spend and decline counts are computed continuously as events arrive.

- Online Feature Storage: Redis
  - Redis provides low-latency access to the most recent customer feature state.
  - This is appropriate for fraud scoring systems where response time is critical.

- Model Serving: FastAPI or Seldon Core
  - The scoring service retrieves customer features from Redis, enriches the incoming transaction, and returns a fraud score in near real time.

### 2. Keeping historical and real-time definitions consistent

- Unified feature logic with Flink SQL
  - The same transformation logic used in the batch feature pipeline should be implemented in the streaming layer.
  - This reduces training-serving skew and ensures consistent definitions across environments.

- Feature store alignment
  - A feature store such as Feast can centralize feature definitions.
  - The offline store can be a warehouse such as Postgres or a lakehouse, while Redis serves as the online store.

### 3. Managing late and out-of-order events

- Event-time processing with watermarking
  - Flink should process events using event_time rather than ingestion_time.
  - Watermarks allow the system to handle small delays and reorderings without breaking the time semantics.

- State management
  - RocksDB can be used as the state backend to spill large state to disk efficiently.

- Dead Letter Queue (DLQ)
  - Events that exceed acceptable lateness thresholds should be routed to a side output or DLQ for auditing and reconciliation.

### 4. Monitoring and reconciliation controls

- Observability
  - Prometheus and Grafana can be used to monitor Kafka lag, Flink throughput, Redis latency, and model latency.

- Reconciliation
  - A daily batch job can recalculate finalized feature values from the source-of-truth data and overwrite drifted online state.
  - This provides a practical control layer between streaming and batch systems.

### 5. Recovery after failure

- Checkpointing to object storage
  - Flink checkpoints and savepoints can be stored in S3-compatible storage such as MinIO or HDFS.

- Offset management
  - Kafka retains messages according to retention policies, allowing Flink to resume from the last known offset after a restart.
  - This supports fault recovery and near exactly-once semantics.

---

This architecture is designed to balance latency, correctness, observability, and operational resilience in a real-time fraud scoring environment.
