# backend/app/services/judge_service.py

import asyncio
import docker
import tempfile
import os
import time
import logging
from typing import Dict, List, Tuple, Optional, Any
from datetime import datetime, timezone

from app.config import settings

logger = logging.getLogger(__name__)


def _utc_now() -> datetime:
    """Get current UTC datetime with timezone."""
    return datetime.now(timezone.utc)


class DockerSandbox:
    """Docker sandbox for safe code execution."""
    
    def __init__(self):
        self.client = None
        self.image_name = "python-runner:latest"
        self._init_docker_client()
    
    def _init_docker_client(self):
        try:
            self.client = docker.from_env()
            self.client.ping()
            logger.info("Docker client initialized successfully")
            self._ensure_image()
        except Exception as e:
            logger.error(f"Failed to initialize Docker client: {e}")
            self.client = None
    
    def _ensure_image(self):
        """Ensure the Python runner image exists."""
        try:
            self.client.images.get(self.image_name)
            logger.info(f"Docker image {self.image_name} found")
        except docker.errors.ImageNotFound:
            logger.info(f"Building Docker image {self.image_name}...")
            dockerfile = """
FROM python:3.10-slim

RUN useradd -m -s /bin/bash runner && \
    mkdir /sandbox && \
    chown -R runner:runner /sandbox

WORKDIR /sandbox
USER runner

CMD ["python", "-c", "import sys; exec(sys.stdin.read())"]
"""
            try:
                with tempfile.NamedTemporaryFile(mode='w', suffix='.Dockerfile', delete=False) as f:
                    f.write(dockerfile)
                    dockerfile_path = f.name
                
                self.client.images.build(
                    path=os.path.dirname(dockerfile_path),
                    dockerfile=os.path.basename(dockerfile_path),
                    tag=self.image_name
                )
                os.unlink(dockerfile_path)
                logger.info(f"Docker image {self.image_name} built successfully")
            except Exception as e:
                logger.error(f"Failed to build Docker image: {e}")
        except Exception as e:
            logger.error(f"Error checking Docker image: {e}")
    
    async def run_code(
        self,
        code: str,
        stdin: str = "",
        timeout: float = 5.0,
        memory_limit: int = 256,
        cpu_limit: float = 0.5
    ) -> Dict[str, Any]:
        """
        Run Python code in Docker container with resource limits.
        
        Args:
            code: Python source code
            stdin: Input data for stdin
            timeout: Time limit in seconds
            memory_limit: Memory limit in MB
            cpu_limit: CPU limit (cores)
        
        Returns:
            Dict with stdout, stderr, exit_code, execution_time, memory_used
        """
        if not self.client:
            # Fallback to subprocess if Docker not available
            logger.warning("Docker not available, using subprocess fallback")
            return await self._run_subprocess_fallback(code, stdin, timeout)
        
        try:
            start_time = time.time()
            
            # Create container with resource limits
            container = self.client.containers.run(
                image=self.image_name,
                command=["python", "-c", code],
                stdin=stdin.encode() if stdin else None,
                mem_limit=f"{memory_limit}m",
                memswap_limit=f"{memory_limit}m",  # No swap
                cpu_period=100000,
                cpu_quota=int(cpu_limit * 100000),
                network_disabled=True,  # No internet access
                read_only=True,  # Read-only filesystem
                remove=False,
                detach=True
            )
            
            # Wait for container to finish
            try:
                result = container.wait(timeout=timeout)
                logs = container.logs(stdout=True, stderr=True).decode('utf-8', errors='ignore')
                
                # Get container stats for memory usage
                try:
                    stats = container.stats(stream=False)
                    memory_used = stats.get('memory_stats', {}).get('usage', 0) // (1024 * 1024)  # MB
                except:
                    memory_used = 0
                
                container.remove()
                
                execution_time = (time.time() - start_time) * 1000  # ms
                
                # Parse stdout and stderr from logs
                # Docker logs combine both, need to separate? For simplicity, treat as stdout
                # In production, use better separation
                
                return {
                    'stdout': logs,
                    'stderr': '',
                    'exit_code': result['StatusCode'],
                    'execution_time': round(execution_time, 2),
                    'memory_used': memory_used
                }
                
            except docker.errors.APIError as e:
                container.kill()
                container.remove()
                execution_time = (time.time() - start_time) * 1000
                return {
                    'stdout': '',
                    'stderr': f'Container error: {str(e)}',
                    'exit_code': -1,
                    'execution_time': round(execution_time, 2),
                    'memory_used': 0
                }
                
        except Exception as e:
            logger.error(f"Docker execution error: {e}")
            return await self._run_subprocess_fallback(code, stdin, timeout)
    
    async def _run_subprocess_fallback(
        self,
        code: str,
        stdin: str = "",
        timeout: float = 5.0
    ) -> Dict[str, Any]:
        """Fallback to subprocess when Docker is not available."""
        import subprocess
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(code)
            temp_file = f.name
        
        try:
            start_time = time.time()
            
            process = subprocess.run(
                ['python', temp_file],
                input=stdin,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            
            execution_time = (time.time() - start_time) * 1000
            
            return {
                'stdout': process.stdout,
                'stderr': process.stderr,
                'exit_code': process.returncode,
                'execution_time': round(execution_time, 2),
                'memory_used': 0
            }
            
        except subprocess.TimeoutExpired:
            execution_time = timeout * 1000
            return {
                'stdout': '',
                'stderr': f'Time limit exceeded ({timeout}s)',
                'exit_code': -1,
                'execution_time': execution_time,
                'memory_used': 0
            }
        except Exception as e:
            logger.error(f"Subprocess execution error: {e}")
            return {
                'stdout': '',
                'stderr': str(e),
                'exit_code': -1,
                'execution_time': 0,
                'memory_used': 0
            }
        finally:
            try:
                os.unlink(temp_file)
            except:
                pass


class JudgeService:
    """Dịch vụ chấm bài - chạy code trong sandbox."""
    
    def __init__(self):
        self.sandbox = None
        self._init_sandbox()
    
    def _init_sandbox(self):
        try:
            self.sandbox = DockerSandbox()
            logger.info("JudgeService initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize JudgeService: {e}")
            self.sandbox = None
    
    async def check_code_safety(self, code: str) -> Tuple[bool, str]:
        """Kiểm tra code có chứa lệnh nguy hiểm không."""
        dangerous_patterns = [
            '__import__', 'eval(', 'exec(', 'open(', 'file(',
            'os.system', 'subprocess', '__builtins__', 'globals()',
            'locals()', '__loader__', '__spec__'
        ]
        
        for pattern in dangerous_patterns:
            if pattern in code:
                # Allow in safe context for imports
                if pattern in ['__import__'] and 'import' in code:
                    continue
                return False, f"Dangerous pattern detected: {pattern}"
        
        return True, "OK"
    
    async def judge_submission(
        self,
        code: str,
        testcases: List[Dict],
        time_limit: float = None,
        memory_limit: int = None,
        problem_id: int = None,
        submission_id: int = None
    ) -> Dict[str, Any]:
        """Chấm một bài nộp với danh sách test cases."""
        if not self.sandbox:
            return {
                'status': 'internal_error',
                'score': 0,
                'passed_testcases': 0,
                'total_testcases': len(testcases),
                'execution_time': 0,
                'memory_used': 0,
                'error_message': 'Judge service not available',
                'test_results': [],
                'judged_at': _utc_now().isoformat()
            }
        
        # Check code safety
        is_safe, safety_message = await self.check_code_safety(code)
        if not is_safe:
            logger.warning(f"Unsafe code detected: {safety_message}")
            return {
                'status': 'runtime_error',
                'score': 0,
                'passed_testcases': 0,
                'total_testcases': len(testcases),
                'execution_time': 0,
                'memory_used': 0,
                'error_message': safety_message,
                'test_results': [],
                'judged_at': _utc_now().isoformat()
            }
        
        time_limit = time_limit or getattr(settings, 'DOCKER_TIMEOUT_SECONDS', 5)
        memory_limit = memory_limit or getattr(settings, 'DOCKER_MEMORY_LIMIT_MB', 256)
        
        logger.info(f"Judging submission {submission_id} for problem {problem_id} with {len(testcases)} testcases")
        
        results = []
        passed = 0
        total_time = 0
        max_memory = 0
        
        for i, tc in enumerate(testcases):
            result = await self._run_single_test(
                code=code,
                input_data=tc.get('input', ''),
                expected_output=tc.get('expected_output', ''),
                time_limit=time_limit,
                memory_limit=memory_limit
            )
            
            results.append(result)
            
            if result['status'] == 'accepted':
                passed += 1
            
            if result.get('execution_time'):
                total_time += result['execution_time']
            if result.get('memory_used'):
                max_memory = max(max_memory, result['memory_used'])
        
        total_testcases = len(testcases)
        
        if total_testcases > 0:
            score = (passed / total_testcases) * 100
        else:
            score = 0
        
        final_status = self._determine_final_status(results, passed, total_testcases)
        
        logger.info(f"Submission {submission_id} judged: status={final_status}, score={score:.2f}, passed={passed}/{total_testcases}")
        
        return {
            'status': final_status,
            'score': round(score, 2),
            'passed_testcases': passed,
            'total_testcases': total_testcases,
            'execution_time': round(total_time, 2),
            'memory_used': max_memory,
            'test_results': results,
            'judged_at': _utc_now().isoformat()
        }
    
    async def _run_single_test(
        self,
        code: str,
        input_data: str,
        expected_output: str,
        time_limit: float,
        memory_limit: int
    ) -> Dict[str, Any]:
        """Chạy một test case duy nhất."""
        start_time = time.time()
        
        try:
            result = await self.sandbox.run_code(
                code=code,
                stdin=input_data,
                timeout=time_limit,
                memory_limit=memory_limit
            )
            
            execution_time = (time.time() - start_time) * 1000
            
            if result.get('exit_code', 0) != 0:
                return {
                    'status': 'runtime_error',
                    'execution_time': round(execution_time, 2),
                    'memory_used': result.get('memory_used', 0),
                    'error_message': result.get('stderr', '')[:500],
                    'actual_output': result.get('stdout', '')[:500]
                }
            
            actual_output = result.get('stdout', '')
            is_correct = self._compare_output(actual_output, expected_output)
            
            if not is_correct:
                return {
                    'status': 'wrong_answer',
                    'execution_time': round(execution_time, 2),
                    'memory_used': result.get('memory_used', 0),
                    'actual_output': actual_output[:500],
                    'expected_output': expected_output[:500]
                }
            
            return {
                'status': 'accepted',
                'execution_time': round(execution_time, 2),
                'memory_used': result.get('memory_used', 0),
                'actual_output': actual_output[:200]
            }
            
        except TimeoutError:
            execution_time = time_limit * 1000
            return {
                'status': 'time_limit_exceeded',
                'execution_time': execution_time,
                'memory_used': 0,
                'error_message': f'Time limit exceeded ({time_limit}s)'
            }
        except Exception as e:
            logger.error(f"Test case execution error: {e}")
            execution_time = (time.time() - start_time) * 1000
            return {
                'status': 'runtime_error',
                'execution_time': round(execution_time, 2),
                'memory_used': 0,
                'error_message': str(e)[:500]
            }
    
    def _compare_output(self, actual: str, expected: str) -> bool:
        """So sánh output với expected output."""
        # Normalize line endings and trailing spaces
        actual_lines = [line.rstrip() for line in actual.splitlines()]
        expected_lines = [line.rstrip() for line in expected.splitlines()]
        
        # Remove trailing empty lines
        while actual_lines and not actual_lines[-1]:
            actual_lines.pop()
        while expected_lines and not expected_lines[-1]:
            expected_lines.pop()
        
        return actual_lines == expected_lines
    
    def _determine_final_status(self, results: List[Dict], passed: int, total: int) -> str:
        """Xác định trạng thái cuối cùng của bài nộp."""
        if passed == total:
            return 'accepted'
        
        for status in ['time_limit_exceeded', 'memory_limit_exceeded', 'runtime_error']:
            if any(r['status'] == status for r in results):
                return status
        
        return 'wrong_answer'


class JudgePool:
    """Pool of judge workers for concurrent execution."""
    
    def __init__(self, max_workers: int = 4):
        self.max_workers = max_workers
        self.judge_service = JudgeService()
        logger.info(f"JudgePool initialized with {max_workers} workers")
    
    async def judge_batch(self, submissions: List[Dict], timeout: float = 60.0) -> List[Dict]:
        """Judge multiple submissions concurrently."""
        semaphore = asyncio.Semaphore(self.max_workers)
        
        async def judge_one(submission: Dict, index: int) -> Dict:
            async with semaphore:
                try:
                    result = await asyncio.wait_for(
                        self.judge_service.judge_submission(
                            code=submission['code'],
                            testcases=submission['testcases'],
                            time_limit=submission.get('time_limit'),
                            memory_limit=submission.get('memory_limit'),
                            problem_id=submission.get('problem_id'),
                            submission_id=submission.get('submission_id')
                        ),
                        timeout=timeout
                    )
                    return {'index': index, 'result': result, 'error': None}
                except asyncio.TimeoutError:
                    return {
                        'index': index,
                        'result': {
                            'status': 'time_limit_exceeded',
                            'score': 0,
                            'error_message': f'Batch judge timeout after {timeout}s'
                        },
                        'error': 'Timeout'
                    }
                except Exception as e:
                    logger.error(f"Error judging submission {submission.get('submission_id')}: {e}")
                    return {
                        'index': index,
                        'result': {
                            'status': 'internal_error',
                            'score': 0,
                            'error_message': str(e)
                        },
                        'error': str(e)
                    }
        
        tasks = [judge_one(sub, i) for i, sub in enumerate(submissions)]
        results = await asyncio.gather(*tasks)
        results.sort(key=lambda x: x['index'])
        return [r['result'] for r in results]


print("=" * 60)
print("✅ JUDGE SERVICE LOADED SUCCESSFULLY")
print("=" * 60)