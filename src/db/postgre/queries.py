GET_EXISTING_ADDRESSES = """
    SELECT address
    FROM unified_addresses
    WHERE address = ANY(:addresses);
"""

GET_EXISTING_HASHES = """
    SELECT hash
    FROM processed_hashes
    WHERE hash = ANY(:hashes);
"""
