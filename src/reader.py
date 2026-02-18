import struct
import zlib

# Column type IDs
TYPE_INT32 = 1
TYPE_FLOAT64 = 2

MAGIC = b"CCF1"


class CustomReader:
    def __init__(self, file_path):
        self.file_path = file_path
        self.num_rows = 0
        self.num_columns = 0
        self.columns = []

    def _read_header(self, f):
        magic = f.read(4)
        if magic != MAGIC:
            raise ValueError("Not a valid custom columnar file.")

        version = struct.unpack("<B", f.read(1))[0]
        self.num_rows = struct.unpack("<Q", f.read(8))[0]
        self.num_columns = struct.unpack("<H", f.read(2))[0]

        # Read column metadata
        self.columns = []
        for _ in range(self.num_columns):
            name_len = struct.unpack("<H", f.read(2))[0]
            name = f.read(name_len).decode("utf-8")
            type_id = struct.unpack("<B", f.read(1))[0]
            uncompressed_size = struct.unpack("<Q", f.read(8))[0]
            compressed_size = struct.unpack("<Q", f.read(8))[0]
            block_offset = struct.unpack("<Q", f.read(8))[0]

            self.columns.append(
                {
                    "name": name,
                    "type_id": type_id,
                    "uncompressed_size": uncompressed_size,
                    "compressed_size": compressed_size,
                    "block_offset": block_offset,
                }
            )

    def read_all(self):
        """Read all columns and return as a list of dictionaries"""
        with open(self.file_path, "rb") as f:
            self._read_header(f)

            data = {}
            for col in self.columns:
                f.seek(col["block_offset"])
                compressed_data = f.read(col["compressed_size"])
                raw_bytes = zlib.decompress(compressed_data)

                values = []
                if col["type_id"] == TYPE_INT32:
                    for i in range(0, len(raw_bytes), 4):
                        values.append(struct.unpack("<i", raw_bytes[i:i+4])[0])
                elif col["type_id"] == TYPE_FLOAT64:
                    for i in range(0, len(raw_bytes), 8):
                        values.append(struct.unpack("<d", raw_bytes[i:i+8])[0])
                else:
                    raise ValueError(f"Unsupported column type: {col['type_id']}")

                data[col["name"]] = values

            # Convert to list of dicts row-wise
            rows = []
            for i in range(self.num_rows):
                row = {col_name: data[col_name][i] for col_name in data}
                rows.append(row)
            return rows

    def read_columns(self, column_names):
        """Selective read of specified columns only"""
        with open(self.file_path, "rb") as f:
            self._read_header(f)

            data = {}
            for col in self.columns:
                if col["name"] not in column_names:
                    continue

                f.seek(col["block_offset"])
                compressed_data = f.read(col["compressed_size"])
                raw_bytes = zlib.decompress(compressed_data)

                values = []
                if col["type_id"] == TYPE_INT32:
                    for i in range(0, len(raw_bytes), 4):
                        values.append(struct.unpack("<i", raw_bytes[i:i+4])[0])
                elif col["type_id"] == TYPE_FLOAT64:
                    for i in range(0, len(raw_bytes), 8):
                        values.append(struct.unpack("<d", raw_bytes[i:i+8])[0])
                else:
                    raise ValueError(f"Unsupported column type: {col['type_id']}")

                data[col["name"]] = values

            # Row-wise dicts
            rows = []
            for i in range(self.num_rows):
                row = {col_name: data[col_name][i] for col_name in data}
                rows.append(row)
            return rows
