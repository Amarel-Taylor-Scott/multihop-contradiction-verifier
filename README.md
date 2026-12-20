# multihop-contradiction-verifier

Lightweight, zero-dependency Python verification harness for cross-document claim grouping, numeric discrepancy detection, and polarity contradiction auditing across multi-source document packets.

## Use Cases
- Financial and legal filing consistency audits
- Supply-chain and labor-contract compliance verification
- Multi-hop RAG and agentic evaluation pipelines

## Quickstart
```bash
PYTHONPATH=src python3 -m multihop_verifier.cli --grid config/default_verifier_grid.json
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## License
MIT
