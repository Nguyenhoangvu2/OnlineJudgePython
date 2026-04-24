# backend/app/utils/file_utils.py

import os
import shutil
import tempfile
import hashlib
import re
from pathlib import Path
from typing import Optional, List, Tuple, Dict, Any
from datetime import datetime
import aiofiles
import asyncio
import logging

logger = logging.getLogger(__name__)


# ================= FILE OPERATIONS =================

def save_code_to_file(code: str, filepath: Optional[str] = None) -> str:
    """
    Save code to a temporary file.
    
    Args:
        code: Python source code
        filepath: Optional custom filepath
    
    Returns:
        Path to the saved file
    """
    if filepath is None:
        # Create temporary file
        fd, filepath = tempfile.mkstemp(suffix=".py", prefix="code_")
        os.close(fd)
    
    try:
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(code)
        logger.debug(f"Code saved to {filepath}")
    except Exception as e:
        logger.error(f"Failed to save code to {filepath}: {e}")
        raise
    
    return filepath


async def save_code_to_file_async(code: str, filepath: Optional[str] = None) -> str:
    """Async version of save_code_to_file."""
    if filepath is None:
        fd, filepath = tempfile.mkstemp(suffix=".py", prefix="code_")
        os.close(fd)
    
    try:
        async with aiofiles.open(filepath, "w", encoding="utf-8") as f:
            await f.write(code)
        logger.debug(f"Code saved to {filepath}")
    except Exception as e:
        logger.error(f"Failed to save code to {filepath}: {e}")
        raise
    
    return filepath


def read_code_from_file(filepath: str) -> str:
    """Read code from a file."""
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        logger.error(f"Failed to read code from {filepath}: {e}")
        raise


async def read_code_from_file_async(filepath: str) -> str:
    """Async version of read_code_from_file."""
    try:
        async with aiofiles.open(filepath, "r", encoding="utf-8") as f:
            return await f.read()
    except Exception as e:
        logger.error(f"Failed to read code from {filepath}: {e}")
        raise


# ================= CLEANUP =================

def cleanup_temp_files(filepaths: List[str]) -> int:
    """
    Clean up temporary files.
    
    Args:
        filepaths: List of file paths to delete
    
    Returns:
        Number of files successfully deleted
    """
    deleted = 0
    for filepath in filepaths:
        try:
            if os.path.exists(filepath):
                os.remove(filepath)
                deleted += 1
                logger.debug(f"Deleted temp file: {filepath}")
        except Exception as e:
            logger.warning(f"Failed to delete {filepath}: {e}")
    
    return deleted


async def cleanup_temp_files_async(filepaths: List[str]) -> int:
    """Async version of cleanup_temp_files."""
    return await asyncio.to_thread(cleanup_temp_files, filepaths)


def get_file_size(filepath: str) -> int:
    """Get file size in bytes."""
    try:
        return os.path.getsize(filepath)
    except Exception as e:
        logger.warning(f"Failed to get file size for {filepath}: {e}")
        return 0


def get_file_extension(filepath: str) -> str:
    """Get file extension."""
    return Path(filepath).suffix.lower()


# ================= VALIDATION =================

def is_valid_python_file(filepath: str) -> Tuple[bool, Optional[str]]:
    """
    Check if file is a valid Python file.
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not os.path.exists(filepath):
        return False, "File does not exist"
    
    if not filepath.endswith(".py"):
        return False, "File must have .py extension"
    
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
        compile(content, filepath, "exec")
        return True, None
    except SyntaxError as e:
        return False, f"Syntax error: {e}"
    except Exception as e:
        return False, f"Invalid Python file: {e}"


def validate_code_size(code: str, max_size_mb: int = 1) -> Tuple[bool, str]:
    """
    Validate that code size is within limits.
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not code:
        return False, "Code is empty"
    
    code_size_bytes = len(code.encode('utf-8'))
    max_size_bytes = max_size_mb * 1024 * 1024
    
    if code_size_bytes > max_size_bytes:
        return False, f"Code too large (max {max_size_mb}MB)"
    
    return True, "OK"


def validate_filename(filename: str) -> Tuple[bool, str]:
    """
    Validate filename for security (prevent path traversal).
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    # Check for path traversal
    if '..' in filename or '/' in filename or '\\' in filename:
        return False, "Invalid filename: path traversal detected"
    
    # Check for dangerous characters
    dangerous_chars = [';', '|', '&', '$', '`', '>', '<', '"', "'"]
    for char in dangerous_chars:
        if char in filename:
            return False, f"Invalid filename: contains dangerous character '{char}'"
    
    return True, "OK"


# ================= CODE HASHING =================

def get_code_hash(code: str) -> str:
    """Generate SHA-256 hash of code."""
    return hashlib.sha256(code.encode('utf-8')).hexdigest()


def get_code_hash_from_file(filepath: str) -> Optional[str]:
    """Generate SHA-256 hash of code from file."""
    try:
        code = read_code_from_file(filepath)
        return get_code_hash(code)
    except Exception as e:
        logger.error(f"Failed to hash file {filepath}: {e}")
        return None


# ================= CODE NORMALIZATION =================

def normalize_code_content(code: str) -> str:
    """
    Normalize code content (remove trailing spaces, fix line endings).
    """
    if not code:
        return ""
    
    # Normalize line endings
    code = code.replace('\r\n', '\n').replace('\r', '\n')
    
    # Remove trailing whitespace from each line
    lines = [line.rstrip() for line in code.split('\n')]
    
    # Remove trailing empty lines
    while lines and not lines[-1]:
        lines.pop()
    
    # Remove leading empty lines
    while lines and not lines[0]:
        lines.pop(0)
    
    return '\n'.join(lines)


def truncate_code(code: str, max_length: int = 10000, max_lines: int = 500) -> str:
    """
    Truncate code for display/storage.
    
    Args:
        code: Source code
        max_length: Maximum characters
        max_lines: Maximum lines
    
    Returns:
        Truncated code
    """
    if not code:
        return ""
    
    if len(code) <= max_length:
        return code
    
    lines = code.split('\n')
    total_lines = len(lines)
    
    # Truncate by lines
    if total_lines > max_lines:
        lines = lines[:max_lines]
        lines.append(f"... (truncated, original {total_lines} lines)")
    
    result = '\n'.join(lines)
    
    # Truncate by characters if still too long
    if len(result) > max_length:
        result = result[:max_length] + "... (truncated)"
    
    return result


# ================= CODE ANALYSIS =================

def extract_imports(code: str) -> List[str]:
    """Extract import statements from code."""
    if not code:
        return []
    
    imports = []
    lines = code.split('\n')
    
    for line in lines:
        line = line.strip()
        if line.startswith('import ') or line.startswith('from '):
            imports.append(line)
    
    return imports


def extract_imported_modules(code: str) -> List[str]:
    """Extract imported module names."""
    if not code:
        return []
    
    modules = []
    lines = code.split('\n')
    
    for line in lines:
        line = line.strip()
        
        # import module
        if line.startswith('import '):
            parts = line[7:].split(',')
            for part in parts:
                module = part.strip().split()[0]
                modules.append(module)
        
        # from module import ...
        elif line.startswith('from '):
            parts = line[5:].split(' import ')
            if len(parts) >= 1:
                module = parts[0].strip()
                modules.append(module)
    
    return list(set(modules))


def extract_functions(code: str) -> List[Dict[str, Any]]:
    """
    Extract function definitions from code using AST.
    """
    if not code:
        return []
    
    try:
        import ast
        
        tree = ast.parse(code)
        functions = []
        
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                functions.append({
                    'name': node.name,
                    'is_async': False,
                    'line_start': node.lineno,
                    'line_end': node.end_lineno or node.lineno,
                    'code': '\n'.join(code.split('\n')[node.lineno - 1:node.end_lineno]),
                    'length': (node.end_lineno or node.lineno) - node.lineno + 1,
                    'line_count': (node.end_lineno or node.lineno) - node.lineno + 1,
                    'args': [arg.arg for arg in node.args.args],
                    'decorators': [d.id for d in node.decorator_list if hasattr(d, 'id')]
                })
            elif isinstance(node, ast.AsyncFunctionDef):
                functions.append({
                    'name': node.name,
                    'is_async': True,
                    'line_start': node.lineno,
                    'line_end': node.end_lineno or node.lineno,
                    'code': '\n'.join(code.split('\n')[node.lineno - 1:node.end_lineno]),
                    'length': (node.end_lineno or node.lineno) - node.lineno + 1,
                    'line_count': (node.end_lineno or node.lineno) - node.lineno + 1,
                    'args': [arg.arg for arg in node.args.args],
                    'decorators': [d.id for d in node.decorator_list if hasattr(d, 'id')]
                })
        
        return functions
    except SyntaxError as e:
        logger.warning(f"Syntax error in extract_functions: {e}")
        return []
    except Exception as e:
        logger.error(f"Error in extract_functions: {e}")
        return []


def extract_classes(code: str) -> List[Dict[str, Any]]:
    """
    Extract class definitions from code using AST.
    """
    if not code:
        return []
    
    try:
        import ast
        
        tree = ast.parse(code)
        classes = []
        
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                classes.append({
                    'name': node.name,
                    'line_start': node.lineno,
                    'line_end': node.end_lineno or node.lineno,
                    'code': '\n'.join(code.split('\n')[node.lineno - 1:node.end_lineno]),
                    'line_count': (node.end_lineno or node.lineno) - node.lineno + 1,
                    'bases': [base.id for base in node.bases if hasattr(base, 'id')],
                    'decorators': [d.id for d in node.decorator_list if hasattr(d, 'id')],
                    'methods': [n.name for n in node.body if isinstance(n, ast.FunctionDef)]
                })
        
        return classes
    except SyntaxError as e:
        logger.warning(f"Syntax error in extract_classes: {e}")
        return []
    except Exception as e:
        logger.error(f"Error in extract_classes: {e}")
        return []


def get_code_statistics(code: str) -> Dict[str, Any]:
    """
    Get comprehensive statistics about the code.
    
    Returns:
        Dict with lines, functions, classes, imports, etc.
    """
    if not code:
        return {
            'total_lines': 0,
            'code_lines': 0,
            'comment_lines': 0,
            'blank_lines': 0,
            'function_count': 0,
            'class_count': 0,
            'import_count': 0,
            'estimated_complexity': 'empty'
        }
    
    lines = code.split('\n')
    total_lines = len(lines)
    
    code_lines = 0
    comment_lines = 0
    blank_lines = 0
    
    for line in lines:
        stripped = line.strip()
        if not stripped:
            blank_lines += 1
        elif stripped.startswith('#'):
            comment_lines += 1
        else:
            code_lines += 1
    
    functions = extract_functions(code)
    classes = extract_classes(code)
    imports = extract_imports(code)
    
    # Estimate complexity
    if total_lines > 500:
        complexity = 'high'
    elif total_lines > 200:
        complexity = 'medium'
    elif total_lines > 50:
        complexity = 'low'
    else:
        complexity = 'very_low'
    
    return {
        'total_lines': total_lines,
        'code_lines': code_lines,
        'comment_lines': comment_lines,
        'blank_lines': blank_lines,
        'function_count': len(functions),
        'class_count': len(classes),
        'import_count': len(imports),
        'estimated_complexity': complexity
    }


# ================= TEMP DIRECTORY =================

def create_temp_directory() -> str:
    """Create a temporary directory and return its path."""
    dirpath = tempfile.mkdtemp(prefix="oj_")
    logger.debug(f"Created temp directory: {dirpath}")
    return dirpath


def cleanup_temp_directory(dirpath: str) -> bool:
    """Delete a temporary directory and all its contents."""
    try:
        if os.path.exists(dirpath):
            shutil.rmtree(dirpath)
            logger.debug(f"Deleted temp directory: {dirpath}")
            return True
    except Exception as e:
        logger.error(f"Failed to delete directory {dirpath}: {e}")
    return False


def get_temp_directory_size(dirpath: str) -> int:
    """Get total size of temporary directory in bytes."""
    total_size = 0
    try:
        for root, dirnames, filenames in os.walk(dirpath):
            for filename in filenames:
                filepath = os.path.join(root, filename)
                total_size += os.path.getsize(filepath)
    except Exception as e:
        logger.warning(f"Failed to get temp directory size: {e}")
    return total_size


# ================= CONTEXT MANAGERS =================

class TempFileManager:
    """Context manager for temporary files."""
    
    def __init__(self, code: str, suffix: str = ".py"):
        self.code = code
        self.suffix = suffix
        self.filepath = None
    
    def __enter__(self):
        self.filepath = save_code_to_file(self.code)
        return self.filepath
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.filepath:
            cleanup_temp_files([self.filepath])
    
    async def __aenter__(self):
        self.filepath = await save_code_to_file_async(self.code)
        return self.filepath
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.filepath:
            await cleanup_temp_files_async([self.filepath])


class TempDirectoryManager:
    """Context manager for temporary directory."""
    
    def __init__(self, auto_cleanup: bool = True):
        self.dirpath = None
        self.auto_cleanup = auto_cleanup
    
    def __enter__(self):
        self.dirpath = create_temp_directory()
        return self.dirpath
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.dirpath and self.auto_cleanup:
            cleanup_temp_directory(self.dirpath)
    
    async def __aenter__(self):
        self.dirpath = await asyncio.to_thread(create_temp_directory)
        return self.dirpath
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.dirpath and self.auto_cleanup:
            await asyncio.to_thread(cleanup_temp_directory, self.dirpath)
    
    def get_size(self) -> int:
        """Get total size of the temporary directory."""
        if self.dirpath:
            return get_temp_directory_size(self.dirpath)
        return 0


# ================= EXPORTS =================

__all__ = [
    # File operations
    "save_code_to_file",
    "save_code_to_file_async",
    "read_code_from_file",
    "read_code_from_file_async",
    
    # Cleanup
    "cleanup_temp_files",
    "cleanup_temp_files_async",
    "get_file_size",
    "get_file_extension",
    
    # Validation
    "is_valid_python_file",
    "validate_code_size",
    "validate_filename",
    
    # Hashing
    "get_code_hash",
    "get_code_hash_from_file",
    
    # Normalization
    "normalize_code_content",
    "truncate_code",
    
    # Analysis
    "extract_imports",
    "extract_imported_modules",
    "extract_functions",
    "extract_classes",
    "get_code_statistics",
    
    # Temp directory
    "create_temp_directory",
    "cleanup_temp_directory",
    "get_temp_directory_size",
    
    # Context managers
    "TempFileManager",
    "TempDirectoryManager",
]


print("=" * 60)
print("✅ FILE UTILS LOADED SUCCESSFULLY")
print("=" * 60)