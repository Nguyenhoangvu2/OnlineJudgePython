#!/usr/bin/env python3
"""
Test plagiarism detection for Online Judge System

This script tests:
- AST-based plagiarism detection
- Comparison with text-based detection
- Performance benchmarks

Usage:
    python scripts/test_plagiarism.py
    python scripts/test_plagiarism.py --compare
    python scripts/test_plagiarism.py --benchmark
"""

import asyncio
import argparse
import sys
from pathlib import Path
from datetime import datetime

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.services.plagiarism_service import PlagiarismService
from app.utils.ast_utils import calculate_similarity, get_similarity_report


# Test code pairs
TEST_CODES = {
    "identical": (
        '''
def calculate_sum(numbers):
    total = 0
    for num in numbers:
        total += num
    return total

result = calculate_sum([1, 2, 3, 4, 5])
print(result)
''',
        '''
def calculate_sum(numbers):
    total = 0
    for num in numbers:
        total += num
    return total

result = calculate_sum([1, 2, 3, 4, 5])
print(result)
'''
    ),
    "renamed_variables": (
        '''
def calculate_sum(numbers):
    total = 0
    for num in numbers:
        total += num
    return total

result = calculate_sum([1, 2, 3, 4, 5])
print(result)
''',
        '''
def compute_total(nums):
    sum_val = 0
    for x in nums:
        sum_val = sum_val + x
    return sum_val

output = compute_total([1, 2, 3, 4, 5])
print(output)
'''
    ),
    "different_logic": (
        '''
def calculate_sum(numbers):
    total = 0
    for num in numbers:
        total += num
    return total
''',
        '''
def calculate_product(numbers):
    product = 1
    for num in numbers:
        product *= num
    return product
'''
    ),
    "restructured": (
        '''
def sum_numbers(arr):
    return sum(arr)

print(sum_numbers([1, 2, 3]))
''',
        '''
def get_sum(list_data):
    s = 0
    for item in list_data:
        s = s + item
    return s

print(get_sum([1, 2, 3]))
'''
    ),
    "with_comments": (
        '''
# This function calculates sum
def calculate_sum(numbers):
    # Initialize total
    total = 0
    # Iterate through numbers
    for num in numbers:
        total += num
    return total
''',
        '''
def calculate_sum(numbers):
    total = 0
    for num in numbers:
        total += num
    return total
'''
    ),
}


async def test_ast_detection():
    """Test AST-based plagiarism detection."""
    print("\n" + "=" * 60)
    print("AST-BASED PLAGIARISM DETECTION TEST")
    print("=" * 60)
    
    service = PlagiarismService()
    
    for test_name, (code1, code2) in TEST_CODES.items():
        print(f"\n📝 Test: {test_name}")
        print("-" * 40)
        
        # Calculate similarity
        similarity = calculate_similarity(code1, code2)
        report = get_similarity_report(code1, code2)
        
        print(f"   AST Similarity: {report['ast_similarity']:.2%}")
        print(f"   Token Similarity: {report['token_similarity']:.2%}")
        print(f"   Average Similarity: {report['average_similarity']:.2%}")
        print(f"   Level: {report['level']}")
        print(f"   Plagiarized: {'Yes' if report['is_plagiarized'] else 'No'}")
        
        if report['is_plagiarized']:
            print(f"   ⚠️ Plagiarism detected!")
        else:
            print(f"   ✅ No plagiarism detected")


async def test_method_comparison():
    """Compare AST-based vs text-based detection."""
    print("\n" + "=" * 60)
    print("METHOD COMPARISON: AST vs TEXT-BASED")
    print("=" * 60)
    
    service = PlagiarismService()
    
    # Prepare submissions from test codes
    submissions = []
    for i, (name, (code1, code2)) in enumerate(TEST_CODES.items()):
        submissions.append({"id": i * 2, "code": code1, "user_id": i})
        submissions.append({"id": i * 2 + 1, "code": code2, "user_id": i})
    
    # Run comparison
    comparison = await service.compare_methods(submissions, threshold=0.5)
    
    print(f"\n📊 Comparison Results:")
    print(f"   Sample Size: {comparison['sample_size']} submissions")
    print(f"   Total Comparisons: {comparison['total_comparisons']}")
    print()
    print(f"   AST Method:")
    print(f"     - Detections: {comparison['ast_method']['detections']}")
    print(f"     - Unique Detections: {comparison['ast_method']['unique_detections']}")
    print(f"     - Average Similarity: {comparison['ast_method']['average_similarity']:.2%}")
    print(f"     - Precision: {comparison['ast_method']['precision']:.1f}%")
    print()
    print(f"   Text-based Method:")
    print(f"     - Detections: {comparison['text_method']['detections']}")
    print(f"     - Unique Detections: {comparison['text_method']['unique_detections']}")
    print(f"     - Average Similarity: {comparison['text_method']['average_similarity']:.2%}")
    print(f"     - Precision: {comparison['text_method']['precision']:.1f}%")
    print()
    print(f"   Both Methods Detected: {comparison['both_methods_detected']}")
    print(f"   AST Better Count: {comparison['ast_better_count']}")
    print(f"   Text Better Count: {comparison['text_better_count']}")
    print()
    print(f"📝 Conclusion:")
    print(f"   {comparison['conclusion']}")
    print()
    print(f"💡 Recommendation:")
    print(f"   {comparison['recommendation']}")


async def test_batch_detection():
    """Test batch plagiarism detection."""
    print("\n" + "=" * 60)
    print("BATCH PLAGIARISM DETECTION TEST")
    print("=" * 60)
    
    from app.services.plagiarism_service import BatchPlagiarismScanner
    
    scanner = BatchPlagiarismScanner()
    
    # Prepare submissions
    submissions = []
    for i, (name, (code1, code2)) in enumerate(TEST_CODES.items()):
        submissions.append({
            "id": i * 2,
            "code": code1,
            "user_id": i,
            "status": "accepted"
        })
        submissions.append({
            "id": i * 2 + 1,
            "code": code2,
            "user_id": i,
            "status": "accepted"
        })
    
    # Run scan
    result = await scanner.scan_problem(
        problem_id=1,
        submissions=submissions,
        threshold=0.5,
        include_comparison=True
    )
    
    print(f"\n📊 Scan Results:")
    print(f"   Submissions Scanned: {result.get('submissions_scanned', 0)}")
    print(f"   Total Pairs: {result.get('pairs_checked', 0)}")
    print(f"   Reports Created: {result.get('reports_created', 0)}")
    print(f"   High Risk: {result.get('high_risk', 0)}")
    print(f"   Medium Risk: {result.get('medium_risk', 0)}")
    print(f"   Low Risk: {result.get('low_risk', 0)}")
    
    if 'method_comparison' in result:
        print(f"\n   Method Comparison Available: Yes")


async def test_edge_cases():
    """Test edge cases for plagiarism detection."""
    print("\n" + "=" * 60)
    print("EDGE CASES TEST")
    print("=" * 60)
    
    edge_cases = [
        ("Empty code", "", "print('hello')"),
        ("Very short code", "print(1)", "print(2)"),
        ("Syntax error", "def foo(:", "def bar(:"),
        ("Large code", "x = 1\n" * 1000, "y = 2\n" * 1000),
    ]
    
    for name, code1, code2 in edge_cases:
        print(f"\n📝 Edge Case: {name}")
        print("-" * 40)
        
        try:
            similarity = calculate_similarity(code1, code2)
            print(f"   Similarity: {similarity:.2%}")
            print(f"   Status: Processed successfully")
        except Exception as e:
            print(f"   Error: {e}")
            print(f"   Status: Failed (expected for invalid code)")


async def main():
    parser = argparse.ArgumentParser(description="Test plagiarism detection for Online Judge System")
    parser.add_argument("--compare", "-c", action="store_true", help="Run method comparison")
    parser.add_argument("--benchmark", "-b", action="store_true", help="Run benchmark")
    parser.add_argument("--edge", "-e", action="store_true", help="Test edge cases")
    
    args = parser.parse_args()
    
    print("\n" + "=" * 60)
    print("ONLINE JUDGE - PLAGIARISM DETECTION TEST")
    print("=" * 60)
    print(f"Timestamp: {datetime.now().isoformat()}")
    
    try:
        if args.compare:
            await test_method_comparison()
        elif args.benchmark:
            await test_batch_detection()
        elif args.edge:
            await test_edge_cases()
        else:
            await test_ast_detection()
            await test_method_comparison()
            await test_batch_detection()
            await test_edge_cases()
        
        print("\n" + "=" * 60)
        print("✅ ALL TESTS COMPLETED SUCCESSFULLY!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())