#!/usr/bin/env python3
"""
Initialize database for Online Judge System

This script:
- Creates all tables
- Creates default admin user
- Sets up initial configuration

Usage:
    python scripts/init_db.py
    python scripts/init_db.py --drop
    python scripts/init_db.py --admin-password mypassword
"""

import asyncio
import argparse
import sys
import os
from pathlib import Path
from datetime import datetime
import getpass

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.database import engine, Base, AsyncSessionLocal
from app.models.user import User, UserRole
from app.models.problem import Problem, ProblemDifficulty
from app.models.submission import Submission, SubmissionStatus
from app.models.testcase import TestCase
from app.models.plagiarism_report import PlagiarismReport
from app.core.security import get_password_hash


async def create_tables(drop_first: bool = False):
    """Create all database tables."""
    print("📊 Creating database tables...")
    
    async with engine.begin() as conn:
        if drop_first:
            print("   Dropping existing tables...")
            await conn.run_sync(Base.metadata.drop_all)
        
        await conn.run_sync(Base.metadata.create_all)
    
    print("✅ Database tables created successfully!")


async def create_admin_user(username: str = "admin", email: str = "admin@onlinejudge.com", password: str = None):
    """Create default admin user."""
    async with AsyncSessionLocal() as db:
        # Check if admin already exists
        from sqlalchemy import select
        result = await db.execute(select(User).where(User.username == username))
        existing = result.scalar_one_or_none()
        
        if existing:
            print(f"⚠️ Admin user '{username}' already exists")
            return existing
        
        # Create admin user
        if not password:
            password = getpass.getpass(f"Enter password for {username}: ")
        
        admin = User(
            username=username,
            email=email,
            hashed_password=get_password_hash(password),
            full_name="System Administrator",
            role=UserRole.ADMIN,
            is_active=True,
            is_verified=True,
            created_at=datetime.utcnow()
        )
        
        db.add(admin)
        await db.commit()
        await db.refresh(admin)
        
        print(f"✅ Admin user '{username}' created successfully!")
        return admin


async def create_sample_problems():
    """Create sample problems for testing."""
    async with AsyncSessionLocal() as db:
        from sqlalchemy import select
        
        # Check if problems already exist
        result = await db.execute(select(Problem))
        existing = result.scalars().all()
        
        if existing:
            print(f"⚠️ {len(existing)} problems already exist, skipping sample problems")
            return
        
        # Sample problem 1: Hello World
        problem1 = Problem(
            title="Hello World",
            description="Viết chương trình in ra 'Hello, World!'",
            input_description="Không có đầu vào",
            output_description="In ra 'Hello, World!'",
            sample_input="",
            sample_output="Hello, World!",
            time_limit=1.0,
            memory_limit=256,
            difficulty=ProblemDifficulty.EASY,
            is_public=True,
            created_by=1,  # Assuming admin user ID is 1
            created_at=datetime.utcnow()
        )
        db.add(problem1)
        await db.flush()
        
        # Test case for Hello World
        tc1 = TestCase(
            problem_id=problem1.id,
            input_data="",
            expected_output="Hello, World!\n",
            is_sample=True,
            weight=1.0,
            sort_order=0
        )
        db.add(tc1)
        
        # Sample problem 2: Sum of Two Numbers
        problem2 = Problem(
            title="Sum of Two Numbers",
            description="Tính tổng của hai số nguyên a và b",
            input_description="Dòng đầu chứa hai số nguyên a và b",
            output_description="In ra tổng của a + b",
            sample_input="3 5\n",
            sample_output="8\n",
            time_limit=1.0,
            memory_limit=256,
            difficulty=ProblemDifficulty.EASY,
            is_public=True,
            created_by=1,
            created_at=datetime.utcnow()
        )
        db.add(problem2)
        await db.flush()
        
        # Test cases for Sum
        test_cases = [
            ("3 5\n", "8\n"),
            ("10 20\n", "30\n"),
            ("-5 5\n", "0\n"),
            ("100 200\n", "300\n"),
            ("0 0\n", "0\n"),
        ]
        
        for i, (input_data, output_data) in enumerate(test_cases):
            tc = TestCase(
                problem_id=problem2.id,
                input_data=input_data,
                expected_output=output_data,
                is_sample=(i == 0),
                weight=1.0,
                sort_order=i
            )
            db.add(tc)
        
        await db.commit()
        
        print(f"✅ Created sample problems: '{problem1.title}' and '{problem2.title}'")


async def check_connection():
    """Check database connection."""
    print("🔌 Checking database connection...")
    
    try:
        async with engine.begin() as conn:
            await conn.execute("SELECT 1")
        print("✅ Database connection successful!")
        return True
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return False


async def main():
    parser = argparse.ArgumentParser(description="Initialize database for Online Judge System")
    parser.add_argument("--drop", action="store_true", help="Drop existing tables before creating")
    parser.add_argument("--admin-username", default="admin", help="Admin username")
    parser.add_argument("--admin-email", default="admin@onlinejudge.com", help="Admin email")
    parser.add_argument("--admin-password", help="Admin password (will prompt if not provided)")
    parser.add_argument("--skip-sample", action="store_true", help="Skip creating sample problems")
    
    args = parser.parse_args()
    
    print("\n" + "=" * 60)
    print("ONLINE JUDGE - DATABASE INITIALIZATION")
    print("=" * 60)
    
    # Check connection
    if not await check_connection():
        sys.exit(1)
    
    # Create tables
    await create_tables(drop_first=args.drop)
    
    # Create admin user
    await create_admin_user(
        username=args.admin_username,
        email=args.admin_email,
        password=args.admin_password
    )
    
    # Create sample problems
    if not args.skip_sample:
        await create_sample_problems()
    
    print("\n" + "=" * 60)
    print("✅ DATABASE INITIALIZATION COMPLETED!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())