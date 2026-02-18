import struct
import csv
import zlib


MAGIC_NUMBER = b"COLM"
VERSION = 1

TYPE_INT32 = 1


class CustomWriter:
    def __init__(self, output_file):
        self.output_file = output_file

    def detect_type(self, column_values):
        # Simple type detection (only INT32 for now)
        try:
            for value in column_values:
                int(value)
            return TYPE_INT32
        except ValueError:
            return None

    def write(self, csv_file_path):

        # Read CSV
        with open(csv_file_path, "r", newline="", encoding="utf-8") as csv_file:
            reader = list(csv.reader(csv_file))
            headers = reader[0]
            rows = reader[1:]

        row_count = len(rows)
        column_count = len(headers)

        # Convert rows → columns
        columns = list(zip(*rows))

        with open(self.output_file, "wb") as f:

            # -------- HEADER --------
            f.write(MAGIC_NUMBER)
            f.write(struct.pack("<B", VERSION))
            f.write(struct.pack("<I", row_count))
            f.write(struct.pack("<I", column_count))

            metadata_positions = []

            # Reserve space for metadata (we'll fill later)
            for col_name in headers:
                name_bytes = col_name.encode("utf-8")
                name_len = len(name_bytes)

                # Name length + name + type + offset + sizes
                metadata_positions.append(f.tell())

                f.write(struct.pack("<B", name_len))
                f.write(name_bytes)

                f.write(struct.pack("<B", 0))  # placeholder for type
                f.write(struct.pack("<Q", 0))  # placeholder offset
                f.write(struct.pack("<Q", 0))  # placeholder compressed size
                f.write(struct.pack("<Q", 0))  # placeholder uncompressed size

            column_metadata = []

            # -------- WRITE COLUMN BLOCKS --------
            for i, column in enumerate(columns):

                column_values = list(column)
                col_type = self.detect_type(column_values)

                if col_type == TYPE_INT32:

                    # Convert to binary
                    raw_data = b"".join(
                        struct.pack("<i", int(value))
                        for value in column_values
                    )

                    uncompressed_size = len(raw_data)

                    # Compress
                    compressed_data = zlib.compress(raw_data)
                    compressed_size = len(compressed_data)

                    block_offset = f.tell()

                    # Write compressed block
                    f.write(compressed_data)

                    column_metadata.append(
                        (col_type, block_offset, compressed_size, uncompressed_size)
                    )

                else:
                    raise ValueError("Currently only INT32 supported in Step 3")

            # -------- UPDATE METADATA --------
            for i, meta_pos in enumerate(metadata_positions):

                col_type, offset, comp_size, uncomp_size = column_metadata[i]

                f.seek(meta_pos + 1 + len(headers[i].encode("utf-8")))

                f.write(struct.pack("<B", col_type))
                f.write(struct.pack("<Q", offset))
                f.write(struct.pack("<Q", comp_size))
                f.write(struct.pack("<Q", uncomp_size))

        print("INT32 column written and compressed successfully!")
