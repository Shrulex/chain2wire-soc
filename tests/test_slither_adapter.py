from services.graph_ml.extractor import extract_code_graph
from services.graph_ml.slither_adapter import (
    SlitherIRRecord,
    attach_slither_ir_records,
)


def test_normalized_slither_ssa_records_become_typed_def_use_edges():
    source = """pragma solidity ^0.8.20;
contract Wallet {
    uint256 balance;
    function update(uint256 amount) public {
        balance = amount;
    }
}
"""
    graph = extract_code_graph(source, "Wallet.sol")
    enriched = attach_slither_ir_records(
        graph,
        [
            SlitherIRRecord(
                line=5,
                function="update(uint256)",
                instruction="balance_1(uint256) := amount_0(uint256)",
                reads=("amount_0",),
                writes=("balance_1",),
            )
        ],
    )

    assert any(edge.relation == "slither_reads" for edge in enriched.edges)
    assert any(edge.relation == "slither_defines" for edge in enriched.edges)
    assert any(edge.relation == "slither_data_dep" for edge in enriched.edges)
