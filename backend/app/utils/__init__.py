# backend/app/utils/__init__.py

"""
Utility functions for Online Judge System.

This package contains utility modules for:
- Docker sandbox for safe code execution
- AST processing for plagiarism detection
- File operations for temporary file management
"""

# ================= Docker Utils =================
from app.utils.docker_sandbox import (
    DockerSandbox,
    SimpleSandbox,
    get_sandbox,
    run_code_in_sandbox,
)

# ================= AST Utils =================
from app.utils.ast_utils import (
    # Normalization
    normalize_code,
    remove_comments,
    normalize_whitespace,
    ASTNormalizer,
    
    # Hashing & Signature
    get_ast_hash,
    get_structure_signature,
    get_token_sequence,
    
    # Similarity
    calculate_similarity,
    calculate_ast_similarity,
    calculate_text_similarity,
    detect_plagiarism_pair,
    get_similarity_report,
    
    # Internal (for advanced usage)
    _calculate_ast_similarity,
    _calculate_token_similarity,
    _calculate_structure_similarity,
)

# ================= File Utils =================
from app.utils.file_utils import (
    # File operations
    save_code_to_file,
    save_code_to_file_async,
    read_code_from_file,
    read_code_from_file_async,
    
    # Cleanup
    cleanup_temp_files,
    cleanup_temp_files_async,
    get_file_size,
    get_file_extension,
    
    # Validation
    is_valid_python_file,
    validate_code_size,
    validate_filename,
    
    # Hashing
    get_code_hash,
    get_code_hash_from_file,
    
    # Normalization
    normalize_code_content,
    truncate_code,
    
    # Analysis
    extract_imports,
    extract_imported_modules,
    extract_functions,
    extract_classes,
    get_code_statistics,
    
    # Temp directory
    create_temp_directory,
    cleanup_temp_directory,
    get_temp_directory_size,
    
    # Context managers
    TempFileManager,
    TempDirectoryManager,
)


# ================= Helper Functions =================

def get_all_utils() -> dict:
    """Return dictionary of all utility functions."""
    return {
        "docker": [
            "DockerSandbox",
            "SimpleSandbox",
            "get_sandbox",
            "run_code_in_sandbox",
        ],
        "ast": [
            "normalize_code",
            "get_ast_hash",
            "calculate_similarity",
            "calculate_ast_similarity",
            "calculate_text_similarity",
            "get_similarity_report",
            "get_structure_signature",
            "get_token_sequence",
        ],
        "file": [
            "save_code_to_file",
            "read_code_from_file",
            "cleanup_temp_files",
            "validate_code_size",
            "extract_functions",
            "extract_classes",
            "get_code_statistics",
        ],
    }


def get_utils_version() -> str:
    """Get version of utils package."""
    return "1.0.0"


def is_docker_available() -> bool:
    """Check if Docker is available."""
    try:
        from app.utils.docker_sandbox import DockerSandbox
        sandbox = DockerSandbox()
        return sandbox.is_available()
    except Exception as e:
        return False


def get_utils_info() -> dict:
    """Get information about all utils modules."""
    return {
        "docker_sandbox": {
            "description": "Docker sandbox for safe code execution",
            "available": is_docker_available(),
            "classes": ["DockerSandbox", "SimpleSandbox"],
            "functions": ["get_sandbox", "run_code_in_sandbox"]
        },
        "ast_utils": {
            "description": "AST processing for plagiarism detection",
            "available": True,
            "functions": ["normalize_code", "calculate_similarity", "get_similarity_report"]
        },
        "file_utils": {
            "description": "File operations for temporary file management",
            "available": True,
            "functions": ["save_code_to_file", "cleanup_temp_files", "extract_functions"]
        }
    }


# ================= Exports =================

__all__ = [
    # Docker utils
    "DockerSandbox",
    "SimpleSandbox",
    "get_sandbox",
    "run_code_in_sandbox",
    
    # AST utils - Normalization
    "normalize_code",
    "remove_comments",
    "normalize_whitespace",
    "ASTNormalizer",
    
    # AST utils - Hashing & Signature
    "get_ast_hash",
    "get_structure_signature",
    "get_token_sequence",
    
    # AST utils - Similarity
    "calculate_similarity",
    "calculate_ast_similarity",
    "calculate_text_similarity",
    "detect_plagiarism_pair",
    "get_similarity_report",
    
    # AST utils - Internal
    "_calculate_ast_similarity",
    "_calculate_token_similarity",
    "_calculate_structure_similarity",
    
    # File utils - Operations
    "save_code_to_file",
    "save_code_to_file_async",
    "read_code_from_file",
    "read_code_from_file_async",
    
    # File utils - Cleanup
    "cleanup_temp_files",
    "cleanup_temp_files_async",
    "get_file_size",
    "get_file_extension",
    
    # File utils - Validation
    "is_valid_python_file",
    "validate_code_size",
    "validate_filename",
    
    # File utils - Hashing
    "get_code_hash",
    "get_code_hash_from_file",
    
    # File utils - Normalization
    "normalize_code_content",
    "truncate_code",
    
    # File utils - Analysis
    "extract_imports",
    "extract_imported_modules",
    "extract_functions",
    "extract_classes",
    "get_code_statistics",
    
    # File utils - Temp directory
    "create_temp_directory",
    "cleanup_temp_directory",
    "get_temp_directory_size",
    
    # File utils - Context managers
    "TempFileManager",
    "TempDirectoryManager",
    
    # Helpers
    "get_all_utils",
    "get_utils_version",
    "is_docker_available",
    "get_utils_info",
]


print("=" * 60)
print("✅ UTILS PACKAGE LOADED SUCCESSFULLY")
print(f"   Docker available: {is_docker_available()}")
print(f"   Modules: docker_sandbox, ast_utils, file_utils")
print("=" * 60)