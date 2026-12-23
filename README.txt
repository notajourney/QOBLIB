QOBLib Reader v0.1 - conservative Phase 2A / Phase 2B prototype

INSTALL
  Unzip at the cloned QOBLIB repository root.
  Files go into my_code/qubo_reader/ (3 Python files).
  Your existing extractor and dataset are not modified.

FIRST VERIFY ONE KNOWN FILE
  python3 -m my_code.qubo_reader.qs extracted_qb/labs/labs006/labs006.qs

PREVIEW FIVE LABS ENTRIES (NO WRITES)
  python3 -m my_code.qubo_reader.inventory --family labs --limit 5 --dry-run

AFTER CHECKING THE OUTPUT
  python3 -m my_code.qubo_reader.inventory --family labs
  python3 -m my_code.qubo_reader.inventory --all

DEFAULT OUTPUTS
  extracted_qb/_reports/QOBLib_LABS_family_info.csv
  extracted_qb/_reports/QOBLib_instances_info.csv

DATA CONTRACT
  - Original stored triplets, 1-based indexing, no coefficient edits.
  - Header Vars / Non-zeros, ObjectiveOffset, commented declaration parsed.
  - Diagonal entries are not graph edges; number of edges is count of
    nonzero off-diagonal pairs; includes isolated variables in dimension.
  - Requires unique upper-triangle pairs i<=j and exact row count.
  - 'declared_direction' originates in comments, which may not reflect
    the actual stored QUBO. Stored direction and convention stay unknown.
  - This is STRUCTURAL parsing, NOT full mathematical validation.
  - Malformed instance aborts CSV publication; the code prints its path.
  - Does not fetch optimal values, compute embeddings or construct BQMs.
