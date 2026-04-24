#!/usr/bin/env python3
"""
Seed test data for Online Judge System

This script populates the database with test data:
- Sample users (students, teachers)
- Sample problems with test cases
- Sample submissions
- Plagiarism reports

Usage:
    python scripts/seed_data.py
    python scripts/seed_data.py --users 50 --problems 20
    python scripts/seed_data.py --clear
"""

import asyncio
import argparse
import sys
import random
from pathlib import Path
from datetime import datetime, timedelta
from faker import Faker

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.database import AsyncSessionLocal
from app.core.security import get_password_hash
from app.models.user import User, UserRole
from app.models.problem import Problem, ProblemDifficulty
from app.models.submission import Submission, SubmissionStatus
from app.models.testcase import TestCase
from app.models.plagiarism_report import PlagiarismReport, PlagiarismLevel

fake = Faker('vi_VN')

# Sample code templates
CODE_TEMPLATES = {
    "accepted": '''
def solve():
    {solution}
    return result

if __name__ == "__main__":
    print(solve())
''',
    "wrong_answer": '''
def solve():
    {solution_wrong}
    return result

if __name__ == "__main__":
    print(solve())
''',
    "time_limit": '''
def solve():
    import time
    time.sleep(10)
    return 0

if __name__ == "__main__":
    print(solve())
''',
    "runtime_error": '''
def solve():
    return 1 / 0

if __name__ == "__main__":
    print(solve())
'''
}

SOLUTIONS = {
    "sum": {
        "correct": "a, b = map(int, input().split())\n    result = a + b",
        "wrong": "a, b = map(int, input().split())\n    result = a - b"
    },
    "fibonacci": {
        "correct": "n = int(input())\n    if n <= 1:\n        result = n\n    else:\n        a, b = 0, 1\n        for _ in range(n):\n            a, b = b, a + b\n        result = a",
        "wrong": "n = int(input())\n    result = n * 2"
    }
}


class DataSeeder:
    """Seed test data for Online Judge System."""

    def __init__(self, verbose: bool = False):
        self.verbose = verbose
        self.users = []
        self.problems = []

    def log(self, message: str):
        """Log message if verbose."""
        if self.verbose:
            print(f"[SEED] {message}")

    async def create_users(self, num_students: int = 30, num_teachers: int = 5):
        """Create sample users."""
        print(f"\n👥 Creating {num_students} students and {num_teachers} teachers...")
        
        async with AsyncSessionLocal() as db:
            # Create teachers
            for i in range(num_teachers):
                teacher = User(
                    username=f"teacher_{i+1}",
                    email=f"teacher_{i+1}@example.com",
                    hashed_password=get_password_hash("password123"),
                    full_name=fake.name(),
                    role=UserRole.TEACHER,
                    is_active=True,
                    is_verified=True,
                    created_at=datetime.utcnow() - timedelta(days=random.randint(1, 365))
                )
                db.add(teacher)
                self.users.append(teacher)
                self.log(f"Created teacher: {teacher.username}")
            
            # Create students
            for i in range(num_students):
                student = User(
                    username=f"student_{i+1}",
                    email=f"student_{i+1}@example.com",
                    hashed_password=get_password_hash("password123"),
                    full_name=fake.name(),
                    student_id=f"2021{random.randint(10000, 99999)}",
                    class_name=f"CNTT-K{random.randint(60, 65)}",
                    role=UserRole.STUDENT,
                    is_active=True,
                    is_verified=True,
                    created_at=datetime.utcnow() - timedelta(days=random.randint(1, 180))
                )
                db.add(student)
                self.users.append(student)
                self.log(f"Created student: {student.username}")
            
            await db.commit()
            
            # Refresh to get IDs
            for user in self.users:
                await db.refresh(user)
        
        print(f"✅ Created {len(self.users)} users")

    async def create_problems(self, num_problems: int = 10):
        """Create sample problems."""
        print(f"\n📝 Creating {num_problems} problems...")
        
        difficulty_levels = [ProblemDifficulty.EASY, ProblemDifficulty.MEDIUM, ProblemDifficulty.HARD]
        
        async with AsyncSessionLocal() as db:
            for i in range(num_problems):
                difficulty = random.choice(difficulty_levels)
                
                problem = Problem(
                    title=f"Problem {i+1}: {fake.sentence(nb_words=3)[:-1]}",
                    description=fake.paragraph(nb_sentences=5),
                    input_description="Dữ liệu đầu vào được mô tả chi tiết trong đề bài.",
                    output_description="Kết quả đầu ra theo yêu cầu.",
                    sample_input="Sample input here\n",
                    sample_output="Sample output here\n",
                    time_limit=random.choice([0.5, 1.0, 2.0]),
                    memory_limit=random.choice([128, 256, 512]),
                    difficulty=difficulty,
                    tags=f"tag1,tag2,tag3",
                    is_public=True,
                    created_by=self.users[0].id if self.users else 1,
                    created_at=datetime.utcnow() - timedelta(days=random.randint(1, 90))
                )
                db.add(problem)
                await db.flush()
                
                # Create test cases
                num_testcases = random.randint(5, 15)
                for j in range(num_testcases):
                    testcase = TestCase(
                        problem_id=problem.id,
                        input_data=f"Input {j+1}\n",
                        expected_output=f"Output {j+1}\n",
                        is_sample=(j < 2),
                        weight=1.0,
                        sort_order=j,
                        is_hidden=(j >= 5)
                    )
                    db.add(testcase)
                
                self.problems.append(problem)
                self.log(f"Created problem: {problem.title} (difficulty: {difficulty.value})")
            
            await db.commit()
            
            # Refresh to get IDs
            for problem in self.problems:
                await db.refresh(problem)
        
        print(f"✅ Created {len(self.problems)} problems")

    async def create_submissions(self, num_submissions: int = 100):
        """Create sample submissions."""
        print(f"\n📤 Creating {num_submissions} submissions...")
        
        statuses = [
            SubmissionStatus.ACCEPTED,
            SubmissionStatus.WRONG_ANSWER,
            SubmissionStatus.TIME_LIMIT_EXCEEDED,
            SubmissionStatus.RUNTIME_ERROR,
            SubmissionStatus.COMPILATION_ERROR
        ]
        weights = [0.4, 0.3, 0.1, 0.1, 0.1]  # 40% accepted
        
        async with AsyncSessionLocal() as db:
            for i in range(num_submissions):
                user = random.choice(self.users)
                problem = random.choice(self.problems)
                status = random.choices(statuses, weights=weights)[0]
                
                # Generate appropriate code based on status
                if status == SubmissionStatus.ACCEPTED:
                    code = CODE_TEMPLATES["accepted"].format(solution=SOLUTIONS["sum"]["correct"])
                elif status == SubmissionStatus.WRONG_ANSWER:
                    code = CODE_TEMPLATES["wrong_answer"].format(solution_wrong=SOLUTIONS["sum"]["wrong"])
                elif status == SubmissionStatus.TIME_LIMIT_EXCEEDED:
                    code = CODE_TEMPLATES["time_limit"]
                else:
                    code = CODE_TEMPLATES["runtime_error"]
                
                submission = Submission(
                    user_id=user.id,
                    problem_id=problem.id,
                    code=code,
                    language="python",
                    status=status,
                    score=100 if status == SubmissionStatus.ACCEPTED else random.randint(0, 50),
                    execution_time=random.uniform(0.01, 2.0) if status != SubmissionStatus.TIME_LIMIT_EXCEEDED else 5.0,
                    memory_used=random.randint(10000, 50000),
                    passed_testcases=random.randint(0, problem.testcases_count or 10) if problem.testcases_count else 0,
                    total_testcases=problem.testcases_count or 10,
                    submitted_at=datetime.utcnow() - timedelta(days=random.randint(0, 30))
                )
                
                db.add(submission)
                
                if (i + 1) % 50 == 0:
                    self.log(f"Created {i + 1}/{num_submissions} submissions")
            
            await db.commit()
        
        print(f"✅ Created {num_submissions} submissions")

    async def create_plagiarism_reports(self, num_reports: int = 20):
        """Create sample plagiarism reports."""
        print(f"\n🔍 Creating {num_reports} plagiarism reports...")
        
        async with AsyncSessionLocal() as db:
            # Get accepted submissions
            from sqlalchemy import select
            result = await db.execute(select(Submission).where(Submission.status == SubmissionStatus.ACCEPTED))
            submissions = result.scalars().all()
            
            if len(submissions) < 2:
                print("⚠️ Not enough accepted submissions to create plagiarism reports")
                return
            
            for i in range(min(num_reports, len(submissions) // 2)):
                sub1, sub2 = random.sample(submissions, 2)
                similarity = random.uniform(0.3, 0.95)
                
                if similarity >= 0.85:
                    level = PlagiarismLevel.VERY_HIGH
                elif similarity >= 0.7:
                    level = PlagiarismLevel.HIGH
                elif similarity >= 0.5:
                    level = PlagiarismLevel.MEDIUM
                elif similarity >= 0.3:
                    level = PlagiarismLevel.LOW
                else:
                    level = PlagiarismLevel.NONE
                
                report = PlagiarismReport(
                    problem_id=sub1.problem_id,
                    submission_id_1=sub1.id,
                    submission_id_2=sub2.id,
                    user_id_1=sub1.user_id,
                    user_id_2=sub2.user_id,
                    similarity_score=similarity,
                    structure_similarity=similarity * random.uniform(0.8, 1.0),
                    token_similarity=similarity * random.uniform(0.7, 0.9),
                    level=level,
                    detected_at=datetime.utcnow() - timedelta(days=random.randint(0, 7)),
                    is_reviewed=random.choice([True, False])
                )
                
                db.add(report)
                self.log(f"Created report for problem {sub1.problem_id}: {similarity:.2%}")
            
            await db.commit()
        
        print(f"✅ Created {num_reports} plagiarism reports")

    async def clear_all_data(self):
        """Clear all data from database."""
        print("\n⚠️ Clearing all data from database...")
        
        async with AsyncSessionLocal() as db:
            await db.execute("DELETE FROM plagiarism_reports")
            await db.execute("DELETE FROM submission_results")
            await db.execute("DELETE FROM submissions")
            await db.execute("DELETE FROM testcases")
            await db.execute("DELETE FROM problems")
            await db.execute("DELETE FROM users")
            await db.commit()
        
        print("✅ All data cleared")
        self.users = []
        self.problems = []


async def main():
    parser = argparse.ArgumentParser(description="Seed test data for Online Judge System")
    parser.add_argument("--users", type=int, default=30, help="Number of students to create")
    parser.add_argument("--teachers", type=int, default=5, help="Number of teachers to create")
    parser.add_argument("--problems", type=int, default=10, help="Number of problems to create")
    parser.add_argument("--submissions", type=int, default=100, help="Number of submissions to create")
    parser.add_argument("--reports", type=int, default=20, help="Number of plagiarism reports to create")
    parser.add_argument("--clear", action="store_true", help="Clear existing data before seeding")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    
    args = parser.parse_args()
    
    print("\n" + "=" * 60)
    print("ONLINE JUDGE - DATA SEEDER")
    print("=" * 60)
    
    seeder = DataSeeder(verbose=args.verbose)
    
    try:
        if args.clear:
            await seeder.clear_all_data()
        
        await seeder.create_users(num_students=args.users, num_teachers=args.teachers)
        await seeder.create_problems(num_problems=args.problems)
        await seeder.create_submissions(num_submissions=args.submissions)
        await seeder.create_plagiarism_reports(num_reports=args.reports)
        
        print("\n" + "=" * 60)
        print("✅ DATA SEEDING COMPLETED!")
        print(f"   Users: {len(seeder.users)}")
        print(f"   Problems: {len(seeder.problems)}")
        print(f"   Submissions: {args.submissions}")
        print(f"   Plagiarism Reports: {args.reports}")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ Seeding failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())