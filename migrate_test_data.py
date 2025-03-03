import pymysql
import psycopg2
import pandas as pd
import os
import tempfile

# MySQL Connection Details
MYSQL_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "root",
    "database": "proteomedb"
}

# PostgreSQL Connection Details (External Render URL)
PG_CONFIG = {
    "host": "dpg-cuu5snij1k6c738j4lk0-a.oregon-postgres.render.com",
    "port": 5432,
    "user": "proteomedb_hqm2_user",
    "password": "ccYNy7uJXVA5eqzwbQNK05sNlbbOerIR",
    "database": "proteomedb_hqm2"
}

# Directory to store CSV files
EXPORT_DIR = "migrated_full_data"
os.makedirs(EXPORT_DIR, exist_ok=True)

# Table mappings: MySQL table → PostgreSQL table
TABLE_MAPPINGS = {
    "protein_data": "protein_data1",
    "protein_name": "protein_name",
    "proteome_data": "proteome_data",
    "proteome_parser": "proteome_parser"
}


def export_mysql_table(mysql_table):
    """Export full records from a MySQL table to a CSV file, handling special characters."""
    try:
        mysql_conn = pymysql.connect(**MYSQL_CONFIG, charset="utf8mb4")
        query = f"SELECT * FROM `{mysql_table}`"
        
        # Read data into Pandas DataFrame
        df = pd.read_sql(query, mysql_conn)
        
        # Save as CSV with proper escaping
        file_path = os.path.join(EXPORT_DIR, f"{mysql_table}.csv")
        df.to_csv(file_path, index=False, sep=",", quoting=1, escapechar="\\")  # Handles special characters
        
        print(f"✅ Exported {len(df)} records from {mysql_table} to {file_path}")
        mysql_conn.close()
        return file_path, len(df)
    except Exception as e:
        print(f"❌ Error exporting {mysql_table}: {e}")
        return None, 0


def import_csv_to_postgresql(pg_table, csv_path, batch_size=500000):
    """Import CSV into PostgreSQL in batches to prevent disk space errors and optimize performance."""
    try:
        pg_conn = psycopg2.connect(**PG_CONFIG)
        pg_cursor = pg_conn.cursor()

        print(f"🔹 Starting import for {pg_table}...")

        # Disable indexes before inserting (improves performance)
        pg_cursor.execute(f"ALTER TABLE {pg_table} SET UNLOGGED;")
        pg_conn.commit()

        # Clear existing data before loading
        pg_cursor.execute(f"TRUNCATE {pg_table} RESTART IDENTITY;")
        pg_conn.commit()

        # Open CSV file and read in chunks
        with open(csv_path, "r", encoding="utf-8") as file:
            header = file.readline()  # Read header separately
            batch = [header]  # Store header

            inserted_rows = 0
            batch_number = 1

            for line in file:
                batch.append(line)
                if len(batch) >= batch_size:
                    with tempfile.NamedTemporaryFile(mode="w+", delete=False, encoding="utf-8") as temp_file:
                        temp_file.writelines(batch)
                        temp_file.flush()  # Ensure data is written to disk

                        with open(temp_file.name, "r", encoding="utf-8") as temp_read_file:
                            pg_cursor.copy_expert(f"COPY {pg_table} FROM STDIN WITH CSV HEADER QUOTE '\"' ESCAPE '\\';", temp_read_file)

                    pg_conn.commit()  # Commit batch
                    inserted_rows += len(batch) - 1  # Exclude header

                    print(f"✅ Batch {batch_number} completed: {len(batch) - 1} records inserted into {pg_table}. Total inserted so far: {inserted_rows}")
                    
                    batch = [header]  # Reset batch with header
                    batch_number += 1

            # Insert remaining records
            if len(batch) > 1:
                with tempfile.NamedTemporaryFile(mode="w+", delete=False, encoding="utf-8") as temp_file:
                    temp_file.writelines(batch)
                    temp_file.flush()

                    with open(temp_file.name, "r", encoding="utf-8") as temp_read_file:
                        pg_cursor.copy_expert(f"COPY {pg_table} FROM STDIN WITH CSV HEADER QUOTE '\"' ESCAPE '\\';", temp_read_file)

                pg_conn.commit()
                inserted_rows += len(batch) - 1  # Exclude header
                
                print(f"✅ Final Batch completed: {len(batch) - 1} records inserted into {pg_table}. Total inserted: {inserted_rows}")

        # Get final row count after insert
        pg_cursor.execute(f"SELECT COUNT(*) FROM {pg_table};")
        row_count = pg_cursor.fetchone()[0]

        # Re-enable indexes and analyze for performance
        pg_cursor.execute(f"ALTER TABLE {pg_table} SET LOGGED;")
        pg_cursor.execute(f"ANALYZE {pg_table};")
        pg_conn.commit()

        print(f"✅ Import completed for {pg_table}: {row_count} total records inserted and index statistics updated.")
        pg_cursor.close()
        pg_conn.close()
        return row_count

    except Exception as e:
        print(f"❌ Error importing {pg_table}: {e}")
        return 0


# Run migration for each table (Full Data)
total_records_migrated = 0
table_summary = {}

for mysql_table, pg_table in TABLE_MAPPINGS.items():
    csv_path, record_count = export_mysql_table(mysql_table)
    if csv_path:
        imported_count = import_csv_to_postgresql(pg_table, csv_path)
        table_summary[pg_table] = imported_count
        total_records_migrated += imported_count

# Print Summary
print("\n✅ Migration Summary:")
for table, count in table_summary.items():
    print(f"🔹 {table}: {count} records migrated.")
print(f"\n🚀 Total records migrated: {total_records_migrated}\n")
