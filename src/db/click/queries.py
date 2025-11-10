GET_TX_COUNTERPARTIES = """
    SELECT address, role
    FROM transfers t
    WHERE
        t.hash = %(hash)s
            AND
        t.timestamp IN (
            SELECT timestamp
            FROM tx_hash_to_timestamp
            WHERE t.hash = %(hash)s
        )
"""

GET_TXS = """
    SELECT hash, address, role, inputs_count, output_count
    FROM transfers
    WHERE address IN %(addresses)s
"""
