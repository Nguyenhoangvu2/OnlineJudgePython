# backend/app/services/problem_service.py

from typing import List, Dict, Optional, Tuple, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, and_, desc, update
from sqlalchemy.sql import expression
import logging
from datetime import datetime, timezone

from app.models.problem import Problem, ProblemDifficulty
from app.models.testcase import TestCase, OutputCheckerType
from app.models.submission import Submission, SubmissionStatus
from app.models.plagiarism_report import PlagiarismReport
from app.schemas.problem import ProblemCreate, ProblemUpdate, TestCaseSchema

logger = logging.getLogger(__name__)


def _utc_now() -> datetime:
    """Get current UTC datetime with timezone."""
    return datetime.now(timezone.utc)


class ProblemService:
    """Dịch vụ quản lý bài tập."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    # ================= CREATE =================
    
    async def create_problem(
        self,
        problem_data: ProblemCreate,
        created_by: int
    ) -> Problem:
        """Tạo bài tập mới."""
        logger.info(f"Creating problem: {problem_data.title} by user {created_by}")
        
        try:
            problem = Problem(
                title=problem_data.title,
                description=problem_data.description,
                short_description=problem_data.description[:200] if problem_data.description else None,
                input_description=problem_data.input_description,
                output_description=problem_data.output_description,
                sample_input=problem_data.sample_input,
                sample_output=problem_data.sample_output,
                explanation=problem_data.explanation,
                constraints=problem_data.constraints,
                time_limit=problem_data.time_limit,
                memory_limit=problem_data.memory_limit,
                cpu_limit=problem_data.cpu_limit,  # ✅ THÊM: CPU limit theo đề cương
                difficulty=problem_data.difficulty,
                tags=problem_data.tags,
                default_score=problem_data.default_score,
                is_public=problem_data.is_public,
                created_by=created_by,
                created_at=_utc_now()
            )
            
            self.db.add(problem)
            await self.db.flush()
            
            # Create test cases
            for idx, tc in enumerate(problem_data.testcases):
                testcase = TestCase(
                    problem_id=problem.id,
                    input_data=tc.input_data,
                    expected_output=tc.expected_output,
                    is_sample=tc.is_sample,
                    weight=tc.weight,
                    description=tc.description,
                    sort_order=idx,
                    output_checker=OutputCheckerType.EXACT
                )
                self.db.add(testcase)
            
            await self.db.commit()
            await self.db.refresh(problem)
            
            logger.info(f"Problem created: id={problem.id}, title={problem.title}, "
                       f"limits: time={problem.time_limit}s, mem={problem.memory_limit}MB, cpu={problem.cpu_limit}cores")
            return problem
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Failed to create problem: {e}")
            raise
    
    # ================= UPDATE =================
    
    async def update_problem(
        self,
        problem_id: int,
        problem_data: ProblemUpdate
    ) -> Optional[Problem]:
        """Cập nhật bài tập."""
        logger.info(f"Updating problem: id={problem_id}")
        
        try:
            problem = await self.get_problem(problem_id, include_hidden=True)
            
            if not problem:
                logger.warning(f"Problem {problem_id} not found")
                return None
            
            update_data = problem_data.model_dump(exclude_unset=True)
            for field, value in update_data.items():
                setattr(problem, field, value)
            
            problem.updated_at = _utc_now()
            
            await self.db.commit()
            await self.db.refresh(problem)
            
            logger.info(f"Problem {problem_id} updated")
            return problem
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Failed to update problem {problem_id}: {e}")
            raise
    
    # ================= GET =================
    
    async def get_problem(
        self,
        problem_id: int,
        include_hidden: bool = False,
        include_deleted: bool = False
    ) -> Optional[Problem]:
        """Lấy bài tập theo ID."""
        query = select(Problem).where(Problem.id == problem_id)
        
        if not include_hidden:
            query = query.where(Problem.is_public == True)
        
        if not include_deleted:
            query = query.where(Problem.is_deleted == False)
        
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def get_problem_with_stats(
        self,
        problem_id: int
    ) -> Optional[Dict[str, Any]]:
        """Lấy bài tập kèm thống kê."""
        problem = await self.get_problem(problem_id)
        
        if not problem:
            return None
        
        stats = await self.get_problem_statistics(problem_id)
        
        return {
            "problem": problem,
            "statistics": stats
        }
    
    async def list_problems(
        self,
        difficulty: Optional[str] = None,
        search: Optional[str] = None,
        tag: Optional[str] = None,
        is_public: Optional[bool] = True,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        limit: int = 50,
        offset: int = 0,
        include_all: bool = False
    ) -> Tuple[List[Problem], int]:
        """Lấy danh sách bài tập."""
        query = select(Problem)
        
        if not include_all:
            query = query.where(Problem.is_deleted == False)
        
        if is_public is not None:
            query = query.where(Problem.is_public == is_public)
        
        if difficulty:
            query = query.where(Problem.difficulty == difficulty)
        
        if search:
            query = query.where(
                or_(
                    Problem.title.ilike(f"%{search}%"),
                    Problem.description.ilike(f"%{search}%")
                )
            )
        
        if tag:
            query = query.where(Problem.tags.ilike(f"%{tag}%"))
        
        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total = await self.db.scalar(count_query) or 0
        
        # Apply sorting
        if sort_by == "created_at":
            order_col = Problem.created_at
        elif sort_by == "title":
            order_col = Problem.title
        elif sort_by == "difficulty":
            order_col = Problem.difficulty
        elif sort_by == "acceptance_rate":
            order_col = (Problem.accepted_submissions / func.nullif(Problem.total_submissions, 0))
        else:
            order_col = Problem.created_at
        
        if sort_order == "desc":
            query = query.order_by(desc(order_col))
        else:
            query = query.order_by(order_col)
        
        # Apply pagination
        query = query.offset(offset).limit(limit)
        
        result = await self.db.execute(query)
        problems = result.scalars().all()
        
        return problems, total
    
    # ================= DELETE =================
    
    async def delete_problem(self, problem_id: int, soft_delete: bool = True) -> bool:
        """Xóa bài tập."""
        logger.info(f"Deleting problem: id={problem_id}, soft={soft_delete}")
        
        problem = await self.get_problem(problem_id, include_hidden=True, include_deleted=True)
        
        if not problem:
            logger.warning(f"Problem {problem_id} not found")
            return False
        
        try:
            if soft_delete:
                problem.is_deleted = True
                problem.deleted_at = _utc_now()
            else:
                await self.db.delete(problem)
            
            await self.db.commit()
            logger.info(f"Problem {problem_id} deleted")
            return True
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Failed to delete problem {problem_id}: {e}")
            return False
    
    async def restore_problem(self, problem_id: int) -> bool:
        """Khôi phục bài tập đã xóa mềm."""
        logger.info(f"Restoring problem: id={problem_id}")
        
        problem = await self.get_problem(problem_id, include_hidden=True, include_deleted=True)
        
        if not problem or not problem.is_deleted:
            return False
        
        problem.is_deleted = False
        problem.deleted_at = None
        
        await self.db.commit()
        logger.info(f"Problem {problem_id} restored")
        return True
    
    # ================= STATISTICS =================
    
    async def get_problem_statistics(self, problem_id: int) -> Dict[str, Any]:
        """Lấy thống kê chi tiết của bài tập."""
        problem = await self.get_problem(problem_id, include_hidden=True)
        
        if not problem:
            return {}
        
        # Get test cases count
        testcase_result = await self.db.execute(
            select(func.count()).where(TestCase.problem_id == problem_id)
        )
        testcase_count = testcase_result.scalar() or 0
        
        sample_count_result = await self.db.execute(
            select(func.count()).where(
                and_(
                    TestCase.problem_id == problem_id,
                    TestCase.is_sample == True
                )
            )
        )
        sample_count = sample_count_result.scalar() or 0
        
        # Get submission statistics by status
        status_stats = {}
        for status in SubmissionStatus:
            count_result = await self.db.execute(
                select(func.count()).where(
                    and_(
                        Submission.problem_id == problem_id,
                        Submission.status == status
                    )
                )
            )
            status_stats[status.value] = count_result.scalar() or 0
        
        # Get best execution time
        best_time_result = await self.db.execute(
            select(func.min(Submission.execution_time))
            .where(
                and_(
                    Submission.problem_id == problem_id,
                    Submission.status == SubmissionStatus.ACCEPTED,
                    Submission.execution_time.isnot(None)
                )
            )
        )
        best_time = best_time_result.scalar()
        
        # Get best memory usage
        best_memory_result = await self.db.execute(
            select(func.min(Submission.memory_used))
            .where(
                and_(
                    Submission.problem_id == problem_id,
                    Submission.status == SubmissionStatus.ACCEPTED,
                    Submission.memory_used.isnot(None)
                )
            )
        )
        best_memory = best_memory_result.scalar()
        
        # Get plagiarism stats from PlagiarismReport table
        plagiarism_result = await self.db.execute(
            select(func.count(PlagiarismReport.id)).where(
                PlagiarismReport.problem_id == problem_id
            )
        )
        plagiarism_count = plagiarism_result.scalar() or 0
        
        return {
            'problem_id': problem_id,
            'title': problem.title,
            'total_submissions': problem.total_submissions,
            'accepted_submissions': problem.accepted_submissions,
            'acceptance_rate': problem.acceptance_rate,
            'testcase_count': testcase_count,
            'sample_testcase_count': sample_count,
            'hidden_testcase_count': testcase_count - sample_count,
            'status_breakdown': status_stats,
            'best_execution_time_ms': round(best_time, 2) if best_time else None,
            'best_memory_usage_kb': best_memory,
            'plagiarism_count': plagiarism_count,
            'plagiarism_rate': round(plagiarism_count / problem.total_submissions * 100, 2) if problem.total_submissions > 0 else 0,
            'difficulty': problem.difficulty,
            'difficulty_display': problem.difficulty_display if hasattr(problem, 'difficulty_display') else None,
            'difficulty_icon': problem.difficulty_icon if hasattr(problem, 'difficulty_icon') else None,
            'resource_limits': {  # ✅ THÊM: Thông tin resource limits
                'time_limit': problem.time_limit,
                'memory_limit': problem.memory_limit,
                'cpu_limit': getattr(problem, 'cpu_limit', 0.5)
            }
        }
    
    # ================= TEST CASES =================
    
    async def get_problem_testcases(
        self,
        problem_id: int,
        include_hidden: bool = False,
        include_sample_only: bool = False
    ) -> List[TestCase]:
        """Lấy danh sách test cases của bài tập."""
        query = select(TestCase).where(TestCase.problem_id == problem_id)
        
        if include_sample_only:
            query = query.where(TestCase.is_sample == True)
        elif not include_hidden:
            query = query.where(TestCase.is_hidden == False)
        
        query = query.order_by(TestCase.sort_order, TestCase.id)
        result = await self.db.execute(query)
        
        return result.scalars().all()
    
    async def add_testcase(
        self,
        problem_id: int,
        input_data: str,
        expected_output: str,
        is_sample: bool = False,
        is_hidden: bool = False,
        weight: float = 1.0,
        description: Optional[str] = None
    ) -> Optional[TestCase]:
        """Thêm test case cho bài tập."""
        logger.info(f"Adding testcase to problem {problem_id}")
        
        problem = await self.get_problem(problem_id, include_hidden=True)
        if not problem:
            logger.warning(f"Problem {problem_id} not found")
            return None
        
        # Get current max order
        max_order_result = await self.db.execute(
            select(func.max(TestCase.sort_order)).where(TestCase.problem_id == problem_id)
        )
        max_order = max_order_result.scalar() or 0
        
        testcase = TestCase(
            problem_id=problem_id,
            input_data=input_data,
            expected_output=expected_output,
            is_sample=is_sample,
            is_hidden=is_hidden,
            weight=weight,
            description=description,
            sort_order=max_order + 1
        )
        
        self.db.add(testcase)
        await self.db.commit()
        await self.db.refresh(testcase)
        
        logger.info(f"Testcase {testcase.id} added to problem {problem_id}")
        return testcase
    
    async def update_testcase(
        self,
        testcase_id: int,
        **kwargs
    ) -> Optional[TestCase]:
        """Cập nhật test case."""
        result = await self.db.execute(
            select(TestCase).where(TestCase.id == testcase_id)
        )
        testcase = result.scalar_one_or_none()
        
        if not testcase:
            return None
        
        for field, value in kwargs.items():
            if hasattr(testcase, field) and value is not None:
                setattr(testcase, field, value)
        
        await self.db.commit()
        await self.db.refresh(testcase)
        
        return testcase
    
    async def delete_testcase(self, testcase_id: int) -> bool:
        """Xóa test case."""
        result = await self.db.execute(
            select(TestCase).where(TestCase.id == testcase_id)
        )
        testcase = result.scalar_one_or_none()
        
        if not testcase:
            return False
        
        await self.db.delete(testcase)
        await self.db.commit()
        
        logger.info(f"Testcase {testcase_id} deleted")
        return True
    
    async def bulk_add_testcases(
        self,
        problem_id: int,
        testcases: List[TestCaseSchema],
        replace_existing: bool = False
    ) -> int:
        """Thêm nhiều test cases cùng lúc."""
        logger.info(f"Bulk adding {len(testcases)} testcases to problem {problem_id}")
        
        problem = await self.get_problem(problem_id, include_hidden=True)
        if not problem:
            raise ValueError(f"Problem {problem_id} not found")
        
        try:
            if replace_existing:
                # Delete existing test cases
                await self.db.execute(
                    TestCase.__table__.delete().where(TestCase.problem_id == problem_id)
                )
            
            # Get current max order
            max_order_result = await self.db.execute(
                select(func.max(TestCase.sort_order)).where(TestCase.problem_id == problem_id)
            )
            max_order = max_order_result.scalar() or 0
            
            # Add new test cases
            for idx, tc in enumerate(testcases):
                testcase = TestCase(
                    problem_id=problem_id,
                    input_data=tc.input_data,
                    expected_output=tc.expected_output,
                    is_sample=tc.is_sample,
                    weight=tc.weight,
                    description=tc.description,
                    sort_order=max_order + idx + 1,
                    output_checker=OutputCheckerType.EXACT
                )
                self.db.add(testcase)
            
            await self.db.commit()
            
            logger.info(f"Added {len(testcases)} testcases to problem {problem_id}")
            return len(testcases)
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Failed to bulk add testcases: {e}")
            raise
    
    # ================= PROBLEM VALIDATION =================
    
    async def validate_problem(self, problem_id: int) -> Dict[str, Any]:
        """
        Kiểm tra tính hợp lệ của bài tập.
        Đảm bảo tuân thủ các ràng buộc theo đề cương (PI 1.3)
        """
        problem = await self.get_problem(problem_id, include_hidden=True)
        
        if not problem:
            return {"valid": False, "error": "Problem not found"}
        
        # ✅ THÊM: Validate resource limits theo đề cương PI 1.3
        # RAM < 128MB
        if problem.memory_limit > 128:
            return {
                "valid": False,
                "error": f"Memory limit {problem.memory_limit}MB exceeds maximum allowed (128MB)"
            }
        
        # CPU < 0.5 Core
        cpu_limit = getattr(problem, 'cpu_limit', 0.5)
        if cpu_limit > 0.5:
            return {
                "valid": False,
                "error": f"CPU limit {cpu_limit} cores exceeds maximum allowed (0.5 cores)"
            }
        
        # Time limit between 0.1 and 10 seconds
        if problem.time_limit < 0.1 or problem.time_limit > 10:
            return {
                "valid": False,
                "error": f"Time limit {problem.time_limit}s must be between 0.1 and 10 seconds"
            }
        
        testcases = await self.get_problem_testcases(problem_id, include_hidden=True)
        
        if not testcases:
            return {"valid": False, "error": "Problem has no test cases"}
        
        sample_testcases = [tc for tc in testcases if tc.is_sample]
        if not sample_testcases:
            return {"valid": False, "error": "Problem has no sample test cases"}
        
        # ✅ THÊM: Kiểm tra trọng số test cases
        total_weight = sum(tc.weight for tc in testcases)
        if abs(total_weight - 100) > 0.01:  # Cho phép sai số nhỏ
            logger.warning(f"Total test case weight is {total_weight}, not 100")
        
        return {
            "valid": True,
            "problem_id": problem_id,
            "title": problem.title,
            "testcase_count": len(testcases),
            "sample_count": len(sample_testcases),
            "hidden_count": len([tc for tc in testcases if tc.is_hidden]),
            "resource_limits": {  # ✅ THÊM: Thông tin chi tiết
                "time_limit": problem.time_limit,
                "memory_limit": problem.memory_limit,
                "cpu_limit": cpu_limit,
                "meets_requirements": cpu_limit <= 0.5 and problem.memory_limit <= 128
            },
            "total_weight": total_weight
        }
    
    # ================= ADDITIONAL METHODS =================
    
    async def get_problem_resource_limits(self, problem_id: int) -> Dict[str, float]:
        """Lấy thông tin resource limits của bài tập (cho Docker sandbox)."""
        problem = await self.get_problem(problem_id, include_hidden=True)
        
        if not problem:
            return {}
        
        return {
            "time_limit": problem.time_limit,
            "memory_limit": problem.memory_limit,
            "cpu_limit": getattr(problem, 'cpu_limit', 0.5)
        }


print("=" * 60)
print("✅ PROBLEM SERVICE LOADED SUCCESSFULLY")
print("   Features:")
print("     - CRUD operations with resource limits (CPU, RAM, Time)")
print("     - Test case management")
print("     - Statistics with plagiarism data")
print("     - Problem validation (PI 1.3 compliant)")
print("     - Resource limit validation: RAM≤128MB, CPU≤0.5 cores")
print("=" * 60)