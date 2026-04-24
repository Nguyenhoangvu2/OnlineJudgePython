# recreate_admin_fixed.py
import sqlite3
import bcrypt
from datetime import datetime

db_path = 'backend/onlinejudge.db'
password = "Admin@123"

# Hash mật khẩu
hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Xóa admin cũ
cursor.execute("DELETE FROM users WHERE username = 'admin'")

# Lấy cấu trúc bảng
cursor.execute("PRAGMA table_info(users)")
columns = [col[1] for col in cursor.fetchall()]

now = datetime.now().isoformat()

# Dữ liệu với role là 'ADMIN' (chữ hoa)
data = {
    'username': 'admin',
    'email': 'admin@example.com',
    'hashed_password': hashed.decode('utf-8'),
    'full_name': 'Administrator',
    'role': 'ADMIN',  # CHỮ HOA
    'is_active': 1,
    'is_verified': 1,
    'login_count': 0,
    'created_at': now,
    'updated_at': now
}

# Chỉ lấy các cột tồn tại
insert_columns = [col for col in data.keys() if col in columns]
insert_values = [data[col] for col in insert_columns]

# Tạo admin mới
sql = f"INSERT INTO users ({', '.join(insert_columns)}) VALUES ({', '.join(['?'] * len(insert_values))})"
cursor.execute(sql, insert_values)
conn.commit()

print("✅ Tạo admin thành công với role = ADMIN")
print("👤 Username: admin")
print(f"🔑 Password: {password}")
print("👔 Role: ADMIN")

# Kiểm tra
cursor.execute("SELECT id, username, role FROM users WHERE username = 'admin'")
user = cursor.fetchone()
print(f"\n📌 Kết quả: ID={user[0]}, Username={user[1]}, Role={user[2]}")

conn.close()