# backend/app/utils/docker_sandbox.py

import docker
import tempfile
import os
import time
import signal
import asyncio
from pathlib import Path
from typing import Dict, Optional, Tuple, List
from docker.models.containers import Container
from docker.errors import DockerException, ContainerError, APIError, NotFound
import logging

from app.config import settings

logger = logging.getLogger(__name__)


class DockerSandbox:
    """
    Docker Sandbox for securely executing untrusted Python code.
    
    Security Features:
    - CPU and memory limits
    - Timeout protection
    - Network isolation (no internet)
    - Read-only filesystem
    - Dropped Linux capabilities
    - No new privileges
    """
    
    # Dangerous patterns for code safety check
    DANGEROUS_PATTERNS = [
        # Module imports
        ("__import__", "Dynamic import not allowed", "high"),
        ("exec(", "exec() function not allowed", "high"),
        ("eval(", "eval() function not allowed", "high"),
        ("compile(", "compile() function not allowed", "high"),
        
        # File operations
        ("open(", "File operations not allowed", "high"),
        ("file(", "File operations not allowed", "high"),
        ("__file__", "File access not allowed", "medium"),
        ("__path__", "Path access not allowed", "medium"),
        
        # System operations
        ("os.", "OS module not allowed", "high"),
        ("sys.", "System module restricted", "medium"),
        ("subprocess", "Subprocess not allowed", "high"),
        ("socket", "Network operations not allowed", "high"),
        
        # Built-in modifications
        ("__builtins__", "Builtins modification not allowed", "high"),
        ("__dict__", "Attribute access restricted", "medium"),
        ("__globals__", "Global access restricted", "medium"),
        
        # Dangerous modules
        ("importlib", "Importlib not allowed", "high"),
        ("ctypes", "CTypes not allowed (memory access)", "high"),
        ("pickle", "Pickle not allowed (security risk)", "high"),
        ("marshal", "Marshal not allowed", "high"),
        
        # Code injection
        ("__code__", "Code object access restricted", "high"),
        ("__getattribute__", "Attribute access restricted", "low"),
        ("__setattr__", "Attribute modification restricted", "low"),
    ]
    
    # Safe modules allowed (whitelist)
    SAFE_MODULES = [
        "math", "random", "datetime", "json", "re", 
        "collections", "itertools", "functools", "typing",
        "string", "decimal", "fractions", "statistics"
    ]
    
    def __init__(self):
        self.docker_client = None
        self._init_docker_client()
    
    def _init_docker_client(self):
        """Initialize Docker client with retry logic."""
        try:
            self.docker_client = docker.from_env()
            self.docker_client.ping()
            logger.info("✅ Docker client initialized successfully")
        except DockerException as e:
            logger.error(f"❌ Failed to initialize Docker client: {e}")
            self.docker_client = None
            logger.warning("Docker not available. Will use subprocess fallback.")
    
    def is_available(self) -> bool:
        """Check if Docker is available."""
        return self.docker_client is not None
    
    async def _run_in_executor(self, func, *args):
        """Run a synchronous function in thread pool."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, func, *args)
    
    async def run_code(
        self,
        code: str,
        stdin: str = "",
        timeout: float = None,
        memory_limit: int = None,
        cpu_limit: float = None,
        max_output_size: int = 1024 * 1024  # 1MB
    ) -> Dict:
        """
        Run Python code in a Docker container sandbox.
        
        Args:
            code: Python source code to execute
            stdin: Input data for stdin
            timeout: Time limit in seconds (default: from settings)
            memory_limit: Memory limit in MB (default: from settings)
            cpu_limit: CPU limit in cores (default: from settings)
            max_output_size: Maximum output size in bytes
        
        Returns:
            Dict with keys: stdout, stderr, exit_code, memory_used, execution_time
        """
        # Fallback if Docker not available
        if not self.is_available():
            logger.warning("Docker not available, using subprocess fallback")
            return await self._run_subprocess_fallback(code, stdin, timeout, max_output_size)
        
        timeout = timeout or getattr(settings, 'DOCKER_TIMEOUT_SECONDS', 5)
        memory_limit = memory_limit or getattr(settings, 'DOCKER_MEMORY_LIMIT_MB', 256)
        cpu_limit = cpu_limit or getattr(settings, 'DOCKER_CPU_LIMIT', 0.5)
        
        # Check code safety first
        is_safe, safety_message = await self.check_code_safety(code)
        if not is_safe:
            logger.warning(f"Code safety check failed: {safety_message}")
            return {
                "stdout": "",
                "stderr": f"Security violation: {safety_message}",
                "exit_code": -1,
                "execution_time": 0,
                "memory_used": 0,
                "error_type": "security"
            }
        
        container = None
        start_time = time.time()
        
        try:
            # Create temporary directory for code
            with tempfile.TemporaryDirectory() as temp_dir:
                temp_path = Path(temp_dir)
                code_file = temp_path / "solution.py"
                code_file.write_text(code, encoding="utf-8")
                
                # Create input file
                input_file = temp_path / "input.txt"
                input_file.write_text(stdin, encoding="utf-8")
                
                # Create wrapper script (without resource module for Windows compatibility)
                wrapper_code = f'''
import sys
import signal

# Set timeout using signal (Unix only, but safe)
def timeout_handler(signum, frame):
    print("Time Limit Exceeded", file=sys.stderr)
    sys.exit(1)

try:
    signal.signal(signal.SIGALRM, timeout_handler)
    signal.alarm({int(timeout)})
except AttributeError:
    # Windows doesn't have SIGALRM, handle differently
    pass

# Redirect stdout/stderr with size limit
class LimitedOutput:
    def __init__(self, max_bytes={max_output_size}):
        self.max_bytes = max_bytes
        self.buffer = []
        self.total = 0
    
    def write(self, data):
        if self.total < self.max_bytes:
            remaining = self.max_bytes - self.total
            if len(data) > remaining:
                data = data[:remaining] + "...\\n[Output truncated]"
            self.buffer.append(data)
            self.total += len(data)
        return len(data)
    
    def flush(self):
        pass
    
    def getvalue(self):
        return ''.join(self.buffer)

sys.stdout = LimitedOutput()
sys.stderr = LimitedOutput()

# Execute user code
try:
    with open('/sandbox/input.txt', 'r') as f:
        input_data = f.read()
    
    # Redirect stdin
    sys.stdin = open('/sandbox/input.txt', 'r')
    
    # Execute
    exec(open('/sandbox/solution.py').read())
    
except Exception as e:
    print(f"Runtime Error: {{e}}", file=sys.stderr)
    sys.exit(1)
'''
                wrapper_file = temp_path / "wrapper.py"
                wrapper_file.write_text(wrapper_code, encoding="utf-8")
                
                # Docker run command
                container = await self._run_in_executor(
                    self.docker_client.containers.run,
                    image="python:3.11-slim",
                    command="python /sandbox/wrapper.py",
                    working_dir="/sandbox",
                    mem_limit=f"{memory_limit}m",
                    nano_cpus=int(cpu_limit * 1e9),
                    network_disabled=getattr(settings, 'DOCKER_NETWORK_DISABLED', True),
                    read_only=True,
                    cap_drop=["ALL"],
                    security_opt=["no-new-privileges:true"],
                    detach=True,
                    volumes={
                        str(temp_path): {
                            "bind": "/sandbox",
                            "mode": "ro"
                        }
                    },
                    labels={
                        "app": "online-judge",
                        "type": "judge-container"
                    }
                )
                
                # Wait for container to finish with timeout
                try:
                    # Use asyncio timeout to handle container wait
                    result = await asyncio.wait_for(
                        self._run_in_executor(container.wait, timeout=timeout + 2),
                        timeout=timeout + 3
                    )
                    exit_code = result.get("StatusCode", -1)
                    
                    # Get logs
                    stdout = ""
                    stderr = ""
                    try:
                        logs = await self._run_in_executor(container.logs, stdout=True, stderr=False)
                        stdout = logs.decode("utf-8", errors="replace")
                        stderr_logs = await self._run_in_executor(container.logs, stdout=False, stderr=True)
                        stderr = stderr_logs.decode("utf-8", errors="replace")
                    except Exception as e:
                        logger.warning(f"Failed to get container logs: {e}")
                    
                except asyncio.TimeoutError:
                    # Timeout - kill container
                    await self._run_in_executor(container.kill)
                    stdout = ""
                    stderr = "Time Limit Exceeded"
                    exit_code = -1
                except Exception as e:
                    logger.error(f"Container wait error: {e}")
                    stdout = ""
                    stderr = f"Internal error: {str(e)}"
                    exit_code = -1
                
                execution_time = (time.time() - start_time) * 1000  # Convert to ms
                
                # Get container stats for memory usage
                memory_used = 0
                try:
                    stats = await self._run_in_executor(container.stats, stream=False)
                    memory_stats = stats.get("memory_stats", {})
                    memory_used = memory_stats.get("usage", 0) // (1024 * 1024)
                except Exception as e:
                    logger.debug(f"Failed to get memory stats: {e}")
                
                # Truncate output if too large
                if len(stdout) > max_output_size:
                    stdout = stdout[:max_output_size] + "\n... [Output truncated]"
                if len(stderr) > max_output_size:
                    stderr = stderr[:max_output_size] + "\n... [Error truncated]"
                
                return {
                    "stdout": stdout,
                    "stderr": stderr,
                    "exit_code": exit_code,
                    "execution_time": round(execution_time, 2),
                    "memory_used": memory_used,
                    "error_type": None if exit_code == 0 else "runtime"
                }
                
        except ContainerError as e:
            logger.error(f"Container error: {e}")
            return {
                "stdout": "",
                "stderr": f"Container error: {str(e)}",
                "exit_code": -1,
                "execution_time": (time.time() - start_time) * 1000,
                "memory_used": 0,
                "error_type": "container_error"
            }
        except Exception as e:
            logger.error(f"Docker execution error: {e}")
            return {
                "stdout": "",
                "stderr": f"Internal error: {str(e)}",
                "exit_code": -1,
                "execution_time": (time.time() - start_time) * 1000,
                "memory_used": 0,
                "error_type": "internal_error"
            }
        finally:
            # Clean up container
            if container:
                try:
                    await self._run_in_executor(container.remove, force=True)
                    logger.debug(f"Container removed")
                except Exception as e:
                    logger.warning(f"Failed to remove container: {e}")
    
    async def _run_subprocess_fallback(
        self,
        code: str,
        stdin: str = "",
        timeout: float = 5.0,
        max_output_size: int = 1024 * 1024
    ) -> Dict:
        """Fallback to subprocess when Docker is not available."""
        import subprocess
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(code)
            temp_file = f.name
        
        try:
            start_time = time.time()
            
            process = await asyncio.create_subprocess_exec(
                'python', temp_file,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(input=stdin.encode()),
                    timeout=timeout
                )
                exit_code = process.returncode
            except asyncio.TimeoutError:
                process.kill()
                await process.wait()
                stdout = b''
                stderr = b'Time Limit Exceeded'
                exit_code = -1
            
            execution_time = (time.time() - start_time) * 1000
            
            stdout_str = stdout.decode('utf-8', errors='replace')[:max_output_size]
            stderr_str = stderr.decode('utf-8', errors='replace')[:max_output_size]
            
            return {
                "stdout": stdout_str,
                "stderr": stderr_str,
                "exit_code": exit_code,
                "execution_time": round(execution_time, 2),
                "memory_used": 0,
                "error_type": None if exit_code == 0 else "runtime"
            }
            
        except Exception as e:
            logger.error(f"Subprocess execution error: {e}")
            return {
                "stdout": "",
                "stderr": str(e),
                "exit_code": -1,
                "execution_time": 0,
                "memory_used": 0,
                "error_type": "internal_error"
            }
        finally:
            try:
                os.unlink(temp_file)
            except:
                pass
    
    async def check_code_safety(self, code: str) -> Tuple[bool, str]:
        """
        Check if code contains dangerous patterns.
        
        Returns:
            (is_safe, message)
        """
        code_lower = code.lower()
        
        # Check for dangerous patterns
        for pattern, message, severity in self.DANGEROUS_PATTERNS:
            if pattern.lower() in code_lower:
                if self._is_in_safe_context(code, pattern):
                    continue
                
                logger.warning(f"Security violation: {message} (severity: {severity})")
                return False, message
        
        # Check imports
        imports = self._extract_imports(code)
        for imp in imports:
            if not self._is_safe_import(imp):
                return False, f"Import '{imp}' is not allowed"
        
        return True, "Code appears safe"
    
    def _is_in_safe_context(self, code: str, pattern: str) -> bool:
        """Check if dangerous pattern is in a safe context."""
        lines = code.split('\n')
        for line in lines:
            if pattern in line and not line.strip().startswith('#'):
                return False
        return True
    
    def _extract_imports(self, code: str) -> List[str]:
        """Extract import statements from code."""
        imports = []
        lines = code.split('\n')
        
        for line in lines:
            line = line.strip()
            if line.startswith('import '):
                parts = line[7:].split(',')
                for part in parts:
                    module = part.strip().split()[0]
                    imports.append(module)
            elif line.startswith('from '):
                parts = line[5:].split(' import ')
                if len(parts) >= 1:
                    module = parts[0].strip()
                    imports.append(module)
        
        return imports
    
    def _is_safe_import(self, module: str) -> bool:
        """Check if module is in safe list."""
        base_module = module.split('.')[0]
        return base_module in self.SAFE_MODULES
    
    async def cleanup_orphaned_containers(self, max_age_hours: int = 1) -> int:
        """Clean up any orphaned containers."""
        if not self.is_available():
            return 0
        
        try:
            containers = await self._run_in_executor(
                self.docker_client.containers.list,
                all=True,
                filters={"status": ["exited", "dead"]}
            )
            
            removed = 0
            for container in containers:
                labels = container.labels
                if labels.get("app") == "online-judge" and labels.get("type") == "judge-container":
                    await self._run_in_executor(container.remove, force=True)
                    removed += 1
            
            return removed
        except Exception as e:
            logger.error(f"Failed to cleanup orphaned containers: {e}")
            return 0


class SimpleSandbox:
    """Simplified sandbox for quick execution."""
    
    def __init__(self):
        self.sandbox = DockerSandbox()
    
    async def execute(self, code: str, input_data: str = "") -> Dict:
        """Execute code with input and return result."""
        return await self.sandbox.run_code(code, input_data)


# ================= GLOBAL INSTANCE =================

_sandbox_instance = None


def get_sandbox() -> DockerSandbox:
    """Get or create global sandbox instance."""
    global _sandbox_instance
    if _sandbox_instance is None:
        _sandbox_instance = DockerSandbox()
    return _sandbox_instance


async def run_code_in_sandbox(code: str, stdin: str = "", **kwargs) -> Dict:
    """Convenience function to run code in sandbox."""
    sandbox = get_sandbox()
    return await sandbox.run_code(code, stdin, **kwargs)


# ================= EXPORTS =================

__all__ = [
    "DockerSandbox",
    "SimpleSandbox",
    "get_sandbox",
    "run_code_in_sandbox",
]


print("=" * 60)
print("✅ DOCKER SANDBOX LOADED SUCCESSFULLY")
print(f"   Docker available: {get_sandbox().is_available()}")
print("=" * 60)