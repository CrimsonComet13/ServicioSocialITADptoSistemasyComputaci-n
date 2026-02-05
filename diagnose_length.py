import sqlite3

try:
    conn = sqlite3.connect('instance/serviciosocial.db')
    cursor = conn.cursor()
    
    # 1. Check existing max length
    cursor.execute("SELECT MAX(LENGTH(role)), role FROM users GROUP BY role")
    print("Existing roles lengths:")
    for row in cursor.fetchall():
        print(row)

    # 2. Test specific user 'SuperAdmin1' with varying lengths
    test_vals = ['a', 'ab', 'abc', 'abcd', '123456789', '1234567890', '12345678901']
    
    for val in test_vals:
        try:
            cursor.execute(f"UPDATE users SET role = ? WHERE control_number='SuperAdmin1'", (val,))
            conn.commit()
            
            cursor.execute("SELECT role FROM users WHERE control_number='SuperAdmin1'")
            res = cursor.fetchone()[0]
            print(f"Tried '{val}' (len {len(val)}) -> Got '{res}'")
        except Exception as e:
            print(f"Error setting '{val}': {e}")
            
    conn.close()
except Exception as e:
    print(f"Error: {e}")
