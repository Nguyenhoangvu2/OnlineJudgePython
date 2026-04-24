#!/usr/bin/env python3
"""
Benchmark script for Online Judge System

This script tests the performance of:
- Code execution in Docker sandbox
- Plagiarism detection with AST
- Database query performance
- API response times

Usage:
    python scripts/benchmark.py
    python scripts/benchmark.py --submissions 100 --testcases 10
    python scripts/benchmark.py --plagiarism --sample-size 50
"""

import asyncio
import time
import json
import argparse
import sys
import os
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any
import statistics

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.database import AsyncSessionLocal
from app.services.judge_service import JudgeService
from app.services.plagiarism_service import PlagiarismService
from app.utils.ast_utils import calculate_similarity, normalize_code

# Sample codes for benchmarking
SAMPLE_CODES = {
    "fibonacci": '''
def fibonacci(n):
    if n <= 1:
        return n
    return fibonacci(n-1) + fibonacci(n-2)

print(fibonacci(10))
''',
    "factorial": '''
def factorial(n):
    result = 1
    for i in range(1, n + 1):
        result *= i
    return result

print(factorial(10))
''',
    "bubble_sort": '''
def bubble_sort(arr):
    n = len(arr)
    for i in range(n):
        for j in range(0, n - i - 1):
            if arr[j] > arr[j + 1]:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
    return arr

print(bubble_sort([64, 34, 25, 12, 22, 11, 90]))
''',
    "prime_check": '''
def is_prime(n):
    if n < 2:
        return False
    for i in range(2, int(n ** 0.5) + 1):
        if n % i == 0:
            return False
    return True

print(is_prime(97))
''',
    "string_reverse": '''
def reverse_string(s):
    return s[::-1]

print(reverse_string("hello world"))
'''
}

SAMPLE_TESTCASES = [
    {"input": "10\n", "expected_output": "55\n"},
    {"input": "5\n", "expected_output": "120\n"},
    {"input": "10\n", "expected_output": "3628800\n"},
    {"input": "97\n", "expected_output": "True\n"},
    {"input": "hello world\n", "expected_output": "dlrow olleh\n"},
]


class Benchmark:
    """Benchmark runner for Online Judge System."""

    def __init__(self, verbose: bool = False):
        self.verbose = verbose
        self.results = {}
        self.judge_service = JudgeService()
        self.plagiarism_service = PlagiarismService()

    def log(self, message: str):
        """Log message if verbose."""
        if self.verbose:
            print(f"[BENCHMARK] {message}")

    async def benchmark_judge_single(self, code: str, testcases: List[Dict]) -> Dict[str, Any]:
        """Benchmark single code execution."""
        start_time = time.time()
        result = await self.judge_service.judge_submission(
            code=code,
            testcases=testcases,
            time_limit=5.0,
            memory_limit=256
        )
        execution_time = (time.time() - start_time) * 1000
        return {
            "execution_time_ms": execution_time,
            "result": result
        }

    async def benchmark_judge_batch(self, codes: List[str], testcases: List[Dict]) -> Dict[str, Any]:
        """Benchmark batch code execution."""
        results = []
        total_start = time.time()
        
        for i, code in enumerate(codes):
            self.log(f"Running benchmark {i+1}/{len(codes)}")
            result = await self.benchmark_judge_single(code, testcases)
            results.append(result)
        
        total_time = (time.time() - total_start) * 1000
        execution_times = [r["execution_time_ms"] for r in results]
        
        return {
            "total_time_ms": total_time,
            "average_time_ms": statistics.mean(execution_times),
            "median_time_ms": statistics.median(execution_times),
            "min_time_ms": min(execution_times),
            "max_time_ms": max(execution_times),
            "std_dev_ms": statistics.stdev(execution_times) if len(execution_times) > 1 else 0,
            "results": results
        }

    async def benchmark_plagiarism_detection(self, codes: List[str]) -> Dict[str, Any]:
        """Benchmark plagiarism detection."""
        submissions = [
            {"id": i, "code": code, "user_id": i}
            for i, code in enumerate(codes)
        ]
        
        start_time = time.time()
        reports = await self.plagiarism_service.detect_plagiarism(submissions, threshold=0.5)
        execution_time = (time.time() - start_time) * 1000
        
        return {
            "execution_time_ms": execution_time,
            "total_pairs": len(reports),
            "reports": reports[:10]  # Return first 10 reports
        }

    async def benchmark_ast_normalization(self, codes: List[str]) -> Dict[str, Any]:
        """Benchmark AST normalization."""
        start_time = time.time()
        normalized = []
        for code in codes:
            normalized.append(normalize_code(code))
        execution_time = (time.time() - start_time) * 1000
        
        return {
            "execution_time_ms": execution_time,
            "total_codes": len(codes),
            "average_time_per_code_ms": execution_time / len(codes)
        }

    async def benchmark_similarity_calculation(self, codes: List[str]) -> Dict[str, Any]:
        """Benchmark similarity calculation between code pairs."""
        pairs = []
        for i in range(len(codes)):
            for j in range(i + 1, len(codes)):
                pairs.append((codes[i], codes[j]))
        
        start_time = time.time()
        similarities = []
        for code1, code2 in pairs:
            sim = calculate_similarity(code1, code2)
            similarities.append(sim)
        execution_time = (time.time() - start_time) * 1000
        
        return {
            "execution_time_ms": execution_time,
            "total_pairs": len(pairs),
            "average_time_per_pair_ms": execution_time / len(pairs) if pairs else 0,
            "similarities": similarities[:10]
        }

    async def benchmark_database_query(self, query: str) -> Dict[str, Any]:
        """Benchmark database query performance."""
        async with AsyncSessionLocal() as db:
            start_time = time.time()
            result = await db.execute(query)
            rows = result.fetchall()
            execution_time = (time.time() - start_time) * 1000
            
            return {
                "execution_time_ms": execution_time,
                "rows_returned": len(rows)
            }

    async def run_all_benchmarks(self, num_submissions: int = 20, num_testcases: int = 5):
        """Run all benchmarks."""
        print("\n" + "=" * 60)
        print("ONLINE JUDGE SYSTEM BENCHMARK")
        print("=" * 60)
        print(f"Timestamp: {datetime.now().isoformat()}")
        print(f"Submissions: {num_submissions}")
        print(f"Test cases: {num_testcases}")
        print("=" * 60)

        # Prepare test data
        codes = list(SAMPLE_CODES.values()) * (num_submissions // len(SAMPLE_CODES) + 1)
        codes = codes[:num_submissions]
        testcases = SAMPLE_TESTCASES[:num_testcases]

        # 1. Judge Single Benchmark
        print("\n📊 1. Judge Single Benchmark")
        result = await self.benchmark_judge_single(codes[0], testcases)
        print(f"   Execution time: {result['execution_time_ms']:.2f} ms")
        print(f"   Status: {result['result']['status']}")
        self.results["judge_single"] = result

        # 2. Judge Batch Benchmark
        print("\n📊 2. Judge Batch Benchmark")
        result = await self.benchmark_judge_batch(codes[:10], testcases)
        print(f"   Total time: {result['total_time_ms']:.2f} ms")
        print(f"   Average time: {result['average_time_ms']:.2f} ms")
        print(f"   Median time: {result['median_time_ms']:.2f} ms")
        print(f"   Min/Max: {result['min_time_ms']:.2f} / {result['max_time_ms']:.2f} ms")
        self.results["judge_batch"] = result

        # 3. Plagiarism Detection Benchmark
        print("\n📊 3. Plagiarism Detection Benchmark")
        result = await self.benchmark_plagiarism_detection(codes)
        print(f"   Execution time: {result['execution_time_ms']:.2f} ms")
        print(f"   Total pairs detected: {result['total_pairs']}")
        self.results["plagiarism_detection"] = result

        # 4. AST Normalization Benchmark
        print("\n📊 4. AST Normalization Benchmark")
        result = await self.benchmark_ast_normalization(codes)
        print(f"   Execution time: {result['execution_time_ms']:.2f} ms")
        print(f"   Average per code: {result['average_time_per_code_ms']:.4f} ms")
        self.results["ast_normalization"] = result

        # 5. Similarity Calculation Benchmark
        print("\n📊 5. Similarity Calculation Benchmark")
        result = await self.benchmark_similarity_calculation(codes[:20])
        print(f"   Execution time: {result['execution_time_ms']:.2f} ms")
        print(f"   Total pairs: {result['total_pairs']}")
        print(f"   Average per pair: {result['average_time_per_pair_ms']:.4f} ms")
        self.results["similarity_calculation"] = result

        # 6. Database Query Benchmark
        print("\n📊 6. Database Query Benchmark")
        result = await self.benchmark_database_query("SELECT 1")
        print(f"   Simple query: {result['execution_time_ms']:.2f} ms")
        self.results["database_simple"] = result

        # Summary
        print("\n" + "=" * 60)
        print("BENCHMARK SUMMARY")
        print("=" * 60)
        
        summary = {
            "judge_single_avg_ms": self.results["judge_single"]["execution_time_ms"],
            "judge_batch_avg_ms": self.results["judge_batch"]["average_time_ms"],
            "plagiarism_detection_ms": self.results["plagiarism_detection"]["execution_time_ms"],
            "ast_normalization_avg_ms": self.results["ast_normalization"]["average_time_per_code_ms"],
            "similarity_calculation_avg_ms": self.results["similarity_calculation"]["average_time_per_pair_ms"],
        }
        
        for key, value in summary.items():
            print(f"   {key}: {value:.2f} ms")
        
        print("=" * 60)
        
        return self.results

    def save_results(self, filename: str = "benchmark_results.json"):
        """Save benchmark results to JSON file."""
        output = {
            "timestamp": datetime.now().isoformat(),
            "results": self.results
        }
        
        with open(filename, "w") as f:
            json.dump(output, f, indent=2, default=str)
        
        print(f"\n✅ Results saved to {filename}")


async def main():
    parser = argparse.ArgumentParser(description="Benchmark Online Judge System")
    parser.add_argument("--submissions", type=int, default=20, help="Number of submissions to test")
    parser.add_argument("--testcases", type=int, default=5, help="Number of test cases")
    parser.add_argument("--plagiarism", action="store_true", help="Run plagiarism benchmark")
    parser.add_argument("--sample-size", type=int, default=50, help="Sample size for plagiarism")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    parser.add_argument("--save", "-s", action="store_true", help="Save results to file")
    
    args = parser.parse_args()
    
    benchmark = Benchmark(verbose=args.verbose)
    
    try:
        results = await benchmark.run_all_benchmarks(
            num_submissions=args.submissions,
            num_testcases=args.testcases
        )
        
        if args.save:
            benchmark.save_results()
        
        print("\n✅ Benchmark completed successfully!")
        
    except Exception as e:
        print(f"\n❌ Benchmark failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())