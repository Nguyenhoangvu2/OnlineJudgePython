# backend/app/services/plagiarism_service.py

from typing import List, Dict, Tuple, Optional, Any
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import logging
import asyncio
from difflib import SequenceMatcher
import re

from app.config import settings

logger = logging.getLogger(__name__)


def _utc_now() -> datetime:
    """Get current UTC datetime with timezone."""
    return datetime.now(timezone.utc)


class PlagiarismService:
    """
    Dịch vụ phát hiện đạo văn mã nguồn bằng AST.
    
    Features:
    - AST-based similarity detection
    - Hash grouping for exact matches
    - Structure signature comparison
    - Text-based comparison (for PI 3.2)
    """
    
    def __init__(self, threshold: float = None):
        self.threshold = threshold or getattr(settings, 'PLAGIARISM_SIMILARITY_THRESHOLD', 0.7)
    
    def calculate_ast_similarity(self, code1: str, code2: str) -> float:
        """Public method to calculate AST-based similarity."""
        try:
            # Try to use AST if available
            from app.utils.ast_utils import calculate_ast_similarity as ast_sim
            return ast_sim(code1, code2)
        except ImportError:
            logger.warning("AST utils not available, using text similarity fallback")
            return self._calculate_text_similarity_sync(code1, code2)
        except Exception as e:
            logger.error(f"Error in AST similarity: {e}")
            return self._calculate_text_similarity_sync(code1, code2)
    
    def calculate_text_similarity(self, code1: str, code2: str) -> float:
        """Public method to calculate text-based similarity."""
        return self._calculate_text_similarity_sync(code1, code2)
    
    def _calculate_text_similarity_sync(self, code1: str, code2: str) -> float:
        """Synchronous version of text similarity calculation."""
        if not code1 or not code2:
            return 0.0
        
        # Normalize code
        def normalize(code: str) -> str:
            # Remove comments
            code = re.sub(r'#.*$', '', code, flags=re.MULTILINE)
            # Remove docstrings
            code = re.sub(r'""".*?"""', '', code, flags=re.DOTALL)
            code = re.sub(r"'''.*?'''", '', code, flags=re.DOTALL)
            # Remove extra whitespace
            code = re.sub(r'\s+', ' ', code)
            return code.strip()
        
        code1_clean = normalize(code1)
        code2_clean = normalize(code2)
        
        if not code1_clean or not code2_clean:
            return 0.0
        
        return SequenceMatcher(None, code1_clean, code2_clean).ratio()
    
    # ================= CORE DETECTION =================
    
    async def detect_plagiarism(
        self,
        submissions: List[Dict],
        threshold: float = None,
        use_text_comparison: bool = False
    ) -> List[Dict]:
        """
        Phát hiện đạo văn giữa các bài nộp.
        
        Args:
            submissions: List of dicts with 'id', 'code', 'user_id'
            threshold: Ngưỡng similarity (0.0 - 1.0)
            use_text_comparison: Include text-based comparison
        
        Returns:
            List of plagiarism reports
        """
        threshold = threshold or self.threshold
        
        if len(submissions) < 2:
            return []
        
        logger.info(f"Detecting plagiarism for {len(submissions)} submissions, threshold={threshold}")
        
        # Preprocess all submissions
        processed = await self._preprocess_submissions(submissions)
        
        # Group by AST hash for exact matches
        hash_groups = defaultdict(list)
        for p in processed:
            if p['ast_hash']:
                hash_groups[p['ast_hash']].append(p)
        
        reports = []
        compared_pairs = set()
        
        # Check exact matches first
        for ast_hash, group in hash_groups.items():
            if len(group) > 1:
                for i in range(len(group)):
                    for j in range(i + 1, len(group)):
                        pair_key = f"{min(group[i]['id'], group[j]['id'])}_{max(group[i]['id'], group[j]['id'])}"
                        if pair_key not in compared_pairs:
                            report = {
                                'submission_id_1': min(group[i]['id'], group[j]['id']),
                                'submission_id_2': max(group[i]['id'], group[j]['id']),
                                'user_id_1': group[i]['user_id'] if group[i]['id'] < group[j]['id'] else group[j]['user_id'],
                                'user_id_2': group[j]['user_id'] if group[i]['id'] < group[j]['id'] else group[i]['user_id'],
                                'similarity_score': 1.0,
                                'structure_similarity': 1.0,
                                'token_similarity': 1.0,
                                'text_similarity': 1.0 if use_text_comparison else None,
                                'method': 'exact_hash',
                                'matched_nodes': group[i]['structure'] if group[i]['structure'] == group[j]['structure'] else None
                            }
                            reports.append(report)
                            compared_pairs.add(pair_key)
        
        # Compare remaining pairs
        remaining = [p for p in processed if p['ast_hash'] not in hash_groups or len(hash_groups[p['ast_hash']]) == 1]
        
        logger.info(f"Comparing {len(remaining)} remaining submissions")
        
        for i in range(len(remaining)):
            for j in range(i + 1, len(remaining)):
                sub1 = remaining[i]
                sub2 = remaining[j]
                
                pair_key = f"{min(sub1['id'], sub2['id'])}_{max(sub1['id'], sub2['id'])}"
                if pair_key in compared_pairs:
                    continue
                
                # Calculate AST-based similarity
                ast_similarity = await self._calculate_ast_similarity(sub1['code'], sub2['code'])
                
                if ast_similarity >= threshold:
                    report = {
                        'submission_id_1': min(sub1['id'], sub2['id']),
                        'submission_id_2': max(sub1['id'], sub2['id']),
                        'user_id_1': sub1['user_id'] if sub1['id'] < sub2['id'] else sub2['user_id'],
                        'user_id_2': sub2['user_id'] if sub1['id'] < sub2['id'] else sub1['user_id'],
                        'similarity_score': round(ast_similarity, 4),
                        'structure_similarity': self._compare_structure(sub1['structure'], sub2['structure']),
                        'token_similarity': self._compare_tokens(sub1['tokens'], sub2['tokens']),
                        'text_similarity': None,
                        'method': 'ast_similarity',
                        'matched_nodes': None
                    }
                    
                    # Add text-based similarity if requested (for PI 3.2)
                    if use_text_comparison:
                        report['text_similarity'] = self._calculate_text_similarity_sync(sub1['code'], sub2['code'])
                    
                    reports.append(report)
                    compared_pairs.add(pair_key)
        
        # Sort by similarity score (highest first)
        reports.sort(key=lambda x: x['similarity_score'], reverse=True)
        
        logger.info(f"Found {len(reports)} plagiarism pairs")
        return reports
    
    # ================= PREPROCESSING =================
    
    async def _preprocess_submissions(self, submissions: List[Dict]) -> List[Dict]:
        """Preprocess all submissions for faster comparison."""
        processed = []
        
        for sub in submissions:
            try:
                code = sub.get('code', '')
                
                # Try to use AST utils if available
                ast_hash = None
                structure = ''
                tokens = []
                
                try:
                    from app.utils.ast_utils import (
                        get_ast_hash, get_structure_signature, get_token_sequence
                    )
                    ast_hash = get_ast_hash(code)
                    structure = get_structure_signature(code)
                    tokens = get_token_sequence(code)
                except ImportError:
                    # Fallback: use simple hash
                    ast_hash = hashlib.md5(code.encode()).hexdigest() if code else None
                    structure = code[:500] if code else ''
                    tokens = code.split() if code else []
                except Exception as e:
                    logger.warning(f"AST processing failed for submission {sub.get('id')}: {e}")
                    ast_hash = hashlib.md5(code.encode()).hexdigest() if code else None
                    structure = code[:500] if code else ''
                    tokens = code.split() if code else []
                
                processed.append({
                    'id': sub['id'],
                    'user_id': sub.get('user_id'),
                    'code': code,
                    'ast_hash': ast_hash,
                    'structure': structure,
                    'tokens': tokens,
                })
            except Exception as e:
                logger.error(f"Failed to preprocess submission {sub.get('id')}: {e}")
                processed.append({
                    'id': sub['id'],
                    'user_id': sub.get('user_id'),
                    'code': sub.get('code', ''),
                    'ast_hash': None,
                    'structure': '',
                    'tokens': [],
                })
        
        return processed
    
    # ================= SIMILARITY CALCULATIONS =================
    
    async def _calculate_ast_similarity(self, code1: str, code2: str) -> float:
        """Calculate similarity using AST."""
        if not code1 or not code2:
            return 0.0
        
        try:
            from app.utils.ast_utils import calculate_ast_similarity as ast_sim
            
            # Run in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(None, ast_sim, code1, code2)
            return result
        except ImportError:
            logger.warning("AST utils not available, using text similarity fallback")
            return self._calculate_text_similarity_sync(code1, code2)
        except Exception as e:
            logger.error(f"Error in AST similarity: {e}")
            return self._calculate_text_similarity_sync(code1, code2)
    
    def _compare_structure(self, struct1: str, struct2: str) -> float:
        """So sánh cấu trúc AST của 2 đoạn code."""
        if not struct1 or not struct2:
            return 0.0
        return SequenceMatcher(None, struct1, struct2).ratio()
    
    def _compare_tokens(self, tokens1: List[str], tokens2: List[str]) -> float:
        """So sánh token sequences."""
        if not tokens1 or not tokens2:
            return 0.0
        
        set1 = set(tokens1)
        set2 = set(tokens2)
        
        if not set1 or not set2:
            return 0.0
        
        intersection = len(set1 & set2)
        union = len(set1 | set2)
        
        return intersection / union if union > 0 else 0.0
    
    # ================= RISK CLASSIFICATION =================
    
    def get_risk_level(self, similarity: float) -> str:
        """Get risk level based on similarity score."""
        if similarity >= 0.85:
            return "very_high"
        elif similarity >= 0.7:
            return "high"
        elif similarity >= 0.5:
            return "medium"
        elif similarity >= 0.3:
            return "low"
        return "none"
    
    def get_risk_color(self, similarity: float) -> str:
        """Get color for risk level."""
        if similarity >= 0.7:
            return "danger"
        elif similarity >= 0.5:
            return "warning"
        elif similarity >= 0.3:
            return "info"
        return "success"
    
    # ================= REPORT GENERATION =================
    
    async def generate_report(
        self,
        problem_id: int,
        reports: List[Dict],
        submissions: List[Dict] = None
    ) -> Dict[str, Any]:
        """Tạo báo cáo đạo văn tổng hợp."""
        
        if not reports:
            return {
                'problem_id': problem_id,
                'total_pairs': 0,
                'high_risk_count': 0,
                'medium_risk_count': 0,
                'low_risk_count': 0,
                'very_low_count': 0,
                'reports': [],
                'top_violators': [],
                'generated_at': _utc_now().isoformat()
            }
        
        # Classify by risk
        very_high = [r for r in reports if r['similarity_score'] >= 0.85]
        high_risk = [r for r in reports if 0.7 <= r['similarity_score'] < 0.85]
        medium_risk = [r for r in reports if 0.5 <= r['similarity_score'] < 0.7]
        low_risk = [r for r in reports if 0.3 <= r['similarity_score'] < 0.5]
        
        # Group by submission to find students with multiple violations
        student_violations = defaultdict(int)
        for r in reports:
            if r.get('user_id_1'):
                student_violations[r['user_id_1']] += 1
            if r.get('user_id_2'):
                student_violations[r['user_id_2']] += 1
        
        top_violators = sorted(
            [{'user_id': k, 'violations': v} for k, v in student_violations.items()],
            key=lambda x: x['violations'],
            reverse=True
        )[:10]
        
        # Add usernames if submissions provided
        if submissions:
            user_map = {s.get('user_id'): s.get('username', 'Unknown') for s in submissions if s.get('user_id')}
            for violator in top_violators:
                violator['username'] = user_map.get(violator['user_id'], 'Unknown')
        
        return {
            'problem_id': problem_id,
            'total_pairs': len(reports),
            'very_high_risk_count': len(very_high),
            'high_risk_count': len(high_risk),
            'medium_risk_count': len(medium_risk),
            'low_risk_count': len(low_risk),
            'very_high_reports': very_high[:20],
            'high_reports': high_risk[:20],
            'medium_reports': medium_risk[:20],
            'top_violators': top_violators,
            'generated_at': _utc_now().isoformat()
        }
    
    # ================= PI 3.2: METHOD COMPARISON =================
    
    async def compare_methods(
        self,
        submissions: List[Dict],
        threshold: float = 0.7
    ) -> Dict[str, Any]:
        """
        SO SÁNH AST-BASED vs TEXT-BASED PLAGIARISM DETECTION.
        """
        logger.info(f"Comparing AST vs Text-based plagiarism on {len(submissions)} submissions")
        
        if len(submissions) < 2:
            return {
                'sample_size': len(submissions),
                'error': 'Need at least 2 submissions for comparison',
                'conclusion': 'Insufficient data for comparison'
            }
        
        # Preprocess
        processed = await self._preprocess_submissions(submissions)
        
        ast_detections = 0
        text_detections = 0
        both_detections = 0
        ast_only = 0
        text_only = 0
        total_pairs = 0
        
        ast_scores = []
        text_scores = []
        compared_pairs = set()
        
        # Compare each pair
        for i in range(len(processed)):
            for j in range(i + 1, len(processed)):
                sub1 = processed[i]
                sub2 = processed[j]
                
                pair_key = f"{min(sub1['id'], sub2['id'])}_{max(sub1['id'], sub2['id'])}"
                if pair_key in compared_pairs:
                    continue
                compared_pairs.add(pair_key)
                
                total_pairs += 1
                
                # Skip same user
                if sub1.get('user_id') and sub2.get('user_id') and sub1['user_id'] == sub2['user_id']:
                    continue
                
                # AST similarity
                ast_sim = await self._calculate_ast_similarity(sub1['code'], sub2['code'])
                ast_scores.append(ast_sim)
                
                # Text similarity
                text_sim = self._calculate_text_similarity_sync(sub1['code'], sub2['code'])
                text_scores.append(text_sim)
                
                ast_flagged = ast_sim >= threshold
                text_flagged = text_sim >= threshold
                
                if ast_flagged:
                    ast_detections += 1
                if text_flagged:
                    text_detections += 1
                if ast_flagged and text_flagged:
                    both_detections += 1
                elif ast_flagged and not text_flagged:
                    ast_only += 1
                elif not ast_flagged and text_flagged:
                    text_only += 1
        
        # Calculate statistics
        avg_ast = sum(ast_scores) / len(ast_scores) if ast_scores else 0
        avg_text = sum(text_scores) / len(text_scores) if text_scores else 0
        
        ast_precision = (both_detections / ast_detections * 100) if ast_detections > 0 else 0
        text_precision = (both_detections / text_detections * 100) if text_detections > 0 else 0
        
        # Generate conclusion
        if ast_detections > text_detections:
            conclusion = "AST-based detection is more effective, finding more plagiarism cases than text-based."
        elif text_detections > ast_detections:
            conclusion = "Text-based detection found more cases, but may include false positives."
        else:
            conclusion = "Both methods detected similar numbers of cases."
        
        recommendation = (
            "AST-based detection is recommended as the primary method because it is robust against "
            "variable renaming, code reformatting, and comment changes. Text-based detection should "
            "be used as a supplementary method to catch direct copy-paste cases."
        )
        
        return {
            'sample_size': len(submissions),
            'total_comparisons': total_pairs,
            'ast_method': {
                'detections': ast_detections,
                'unique_detections': ast_only,
                'average_similarity': round(avg_ast, 4),
                'precision': round(ast_precision, 1),
                'description': 'Uses Abstract Syntax Tree to compare code structure'
            },
            'text_method': {
                'detections': text_detections,
                'unique_detections': text_only,
                'average_similarity': round(avg_text, 4),
                'precision': round(text_precision, 1),
                'description': 'Uses string matching to compare raw source code'
            },
            'both_methods_detected': both_detections,
            'ast_better_count': ast_only,
            'text_better_count': text_only,
            'conclusion': conclusion,
            'recommendation': recommendation
        }


class BatchPlagiarismScanner:
    """Scanner quét đạo văn hàng loạt."""
    
    def __init__(self):
        self.service = PlagiarismService()
    
    async def scan_problem(
        self,
        problem_id: int,
        submissions: List[Dict],
        threshold: float = 0.7,
        include_comparison: bool = False
    ) -> Dict[str, Any]:
        """Quét đạo văn cho toàn bộ bài tập."""
        
        logger.info(f"Scanning problem {problem_id} with {len(submissions)} submissions...")
        
        if len(submissions) < 2:
            return {
                'problem_id': problem_id,
                'total_pairs': 0,
                'reports': [],
                'message': 'Need at least 2 submissions'
            }
        
        # Detect plagiarism
        reports = await self.service.detect_plagiarism(submissions, threshold)
        
        # Generate report
        report = await self.service.generate_report(problem_id, reports, submissions)
        
        # Include method comparison if requested
        if include_comparison:
            comparison = await self.service.compare_methods(submissions, threshold)
            report['method_comparison'] = comparison
        
        logger.info(f"Found {len(reports)} plagiarism pairs for problem {problem_id}")
        
        return report


print("=" * 60)
print("✅ PLAGIARISM SERVICE LOADED SUCCESSFULLY")
print("=" * 60)