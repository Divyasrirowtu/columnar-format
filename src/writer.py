import struct
import zlib
import csv

# Column type IDs
TYPE_INT32 = 1
TYPE_FLOAT64 = 2

MAGIC = b"CCF1"  # Custom columnar file magic number
VERSION = 1


class CustomWriter:
    def __init__(self, output_file):
        self.output_file = output_file

    def detect_type(self, column_values):
        """Detect INT32 or FLOAT64 based on column values"""
        try:
            for value in column_values:
                int(value)
            return TYPE_INT32
        except ValueError:
            pass

        try:
            for value in column_values:
                float(value)
            return TYPE_FLOAT64
        except ValueError:
            return None

    def write(self, csv_file_path):
        """Write CSV data into custom binary columnar format"""
        # Read CSV
        with open(csv_file_path, newline="", encoding="utf-8") as f:
            reader = csv.reader(f)
            header = next(reader)
            rows = list(reader)

        num_rows = len(rows)
        num_columns = len(header)

        # Transpose columns
        columns = list(zip(*rows))

        column_metadata = []

        with open(self.output_file, "wb") as f:
            # Write header magic + version
            f.write(MAGIC)
            f.write(struct.pack("<B", VERSION))  # 1 byte
            f.write(struct.pack("<Q", num_rows))  # uint64 total rows
            f.write(struct.pack("<H", num_columns))  # uint16 total columns

            # Reserve space for column metadata
            header_offset = f.tell()
            f.seek(header_offset + num_columns * 100)  # Temporary large space

            # Write column data blocks
            for col_idx, col_name in enumerate(header):
                col_values = list(columns[col_idx])
                col_type = self.detect_type(col_values)

                if col_type == TYPE_INT32:
                    raw_bytes = b"".join(struct.pack("<i", int(v)) for v in col_values)
                elif col_type == TYPE_FLOAT64:
                    raw_bytes = b"".join(struct.pack("<d", float(v)) for v in col_values)
                else:
                    raise ValueError(
                        f"Unsupported type in column '{col_name}', only INT32/FLOAT64 allowed"
                    )

                uncompressed_size = len(raw_bytes)
                compressed_bytes = zlib.compress(raw_bytes)
                compressed_size = len(compressed_bytes)
                block_offset = f.tell()
                f.write(compressed_bytes)

                column_metadata.append(
                    {
                        "name": col_name,
                        "type_id": col_type,
                        "block_offset": block_offset,
                        "compressed_size": compressed_size,
                        "uncompressed_size": uncompressed_size,
                    }
                )

            # Go back and write column metadata
            f.seek(header_offset)
            for meta in column_metadata:
                name_bytes = meta["name"].encode("utf-8")
                f.write(struct.pack("<H", len(name_bytes)))  # Name length
                f.write(name_bytes)  # Name bytes
                f.write(struct.pack("<B", meta["type_id"]))  # Type
                f.write(struct.pack("<Q", meta["uncompressed_size"]))  # Original size
                f.write(struct.pack("<Q", meta["compressed_size"]))  # Compressed size
                f.write(struct.pack("<Q", meta["block_offset"]))  # Offset of block
