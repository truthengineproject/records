# DP2 draw: block h explorer readings (prereg §8 f2)

Read 2026-12-06 ~14:44–14:46 UTC by the Architect with WebFetch (cache-busting query strings).

| Read | mempool.space | blockstream.info |
|---|---|---|
| /api/block-height/979006 | 0000000000000000000172c56a90e6e905d6f1f73f75fc490a1ead029b867932 | 0000000000000000000172c56a90e6e905d6f1f73f75fc490a1ead029b867932 |
| /api/block-height/979011 (6th confirmation present) | 000000000000000000002d1c39cd11460cd0e703e721b2863bc06d035fed1403 | 000000000000000000002d1c39cd11460cd0e703e721b2863bc06d035fed1403 |
| /api/block/<979006 hash> | height 979006, timestamp 1796556044, previousblockhash 000000000000000000015a523e13d450decae908c34256b59566b1ba520cd100 | — |
| /api/blocks/tip/height | 978977 (fetch tool's stored copy from 05:49 UTC; stale) | 978949 (stored copy from 00:42 UTC; stale) |

The tip endpoints returned stale cached copies, so confirmations were established from block 979011 being served by both explorers (979006 + 5), i.e. at least 6 confirmations. An earlier attempt at 09:00 UTC (scheduled) could not read either explorer (fetch approval unanswered).
