# VQR1 sender compatibility specification

Source of truth: this repository's `protocol.py`, `config.py`, and receiver fixtures.

- Version: integer `1`; frame kind `k` is `m` (metadata) or `d` (data).
- Each file gets its own random 16-character uppercase hexadecimal `id`.
- Metadata JSON keys: `v`, `k`, `id`, `fn` (basename), `sz` (bytes), `cs` (chunk bytes), `tc` (chunk count), `sha256` (lowercase whole-file SHA-256).
- Data JSON keys: `v`, `k`, `id`, `i` (zero-based index), `n` (total chunks), `d` (padded URL-safe Base64).
- Frames are compact UTF-8 JSON. Chunk size is 700 bytes; receiver accepts dynamic positive chunk sizes. At least one chunk is sent for an empty file.
- Send metadata first, repeat it before data chunk indices divisible by 10 (except index 0), and send it once at the end. Receiver can accept data before metadata and out of order.
- Receiver maximum file size is 10 MiB. Compression and encryption are not used.
- Receiver verifies exact byte size and SHA-256 before saving.

The checked-in `tests/helpers.py` confirms the every-10-chunk metadata cadence. `FULL_FRAME_INTERVAL=12` in `config.py` is a receiver scanning interval, not the sender metadata cadence.
