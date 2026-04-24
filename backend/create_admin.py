# backend/create_admin.py
import asyncio
from sqlalchemy import select
from app.core.database import AsyncSessionLocal
from app.models.user import User, UserRole
from app.core.security import get_password_hash
async def create_admin():
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(User).where(User.username == "admin"))
        existing = result.scalar_one_or_none()
        if existing:
            print("Admin already exists!")
            return
        admin = User(
            username="admin",
            email="admin@onlinejudge.com",
            hashed_password=get_password_hash("Admin@123456"),
            full_name="Administrator",
            role=UserRole.ADMIN,
            is_active=True,
            is_verified=True
        )
        db.add(admin)
        await db.commit()
        print("✅ Admin created successfully!")
        print(f"   Username: admin")
        print(f"   Password: Admin@123456")
if __name__ == "__main__":
    asyncio.run(create_admin())
