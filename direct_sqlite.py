import sqlite3

print("--- SQLITE3 DIRECT ACCESS ---")
try:
    conn = sqlite3.connect('instance/serviciosocial.db')
    cursor = conn.cursor()
    
    # 1. Schema
    cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='users'")
    schema = cursor.fetchone()
    if schema:
        print(f"SCHEMA:\n{schema[0]}")
    else:
        print("Table users not found.")

    # 2. Check Data
    cursor.execute("SELECT control_number, role FROM users WHERE control_number='SuperAdmin1'")
    row = cursor.fetchone()
    print(f"Current Row: {row}")
    
    conn.close()
except Exception as e:
    print(f"Error: {e}")
