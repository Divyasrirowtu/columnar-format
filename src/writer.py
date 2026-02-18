import struct
import csv


MAGIC_NUMBER = b"COLM"
VERSION = 1


class CustomWriter:
    def __init__(self, output_file):
        self.output_file = output_file

    def write(self, csv_file_path):
        # Read CSV data
        with open(csv_file_path, "r", newline="", encoding="utf-8") as csv_file:
            reader = list(csv.reader(csv_file))
            header = reader[0]
            rows = reader[1:]

        row_count = len(rows)
        column_count = len(header)

        # Open output file in binary mode
        with open(self.output_file, "wb") as f:

            # 1️⃣ Write Magic Number (4 bytes)
            f.write(MAGIC_NUMBER)

            # 2️⃣ Write Version (1 byte)
            f.write(struct.pack("<B", VERSION))

            # 3️⃣ Write Row Count (4 bytes, little-endian)
            f.write(struct.pack("<I", row_count))

            # 4️⃣ Write Column Count (4 bytes, little-endian)
            f.write(struct.pack("<I", column_count))

            print("Header written successfully!")
            print(f"Rows: {row_count}")
            print(f"Columns: {column_count}")
