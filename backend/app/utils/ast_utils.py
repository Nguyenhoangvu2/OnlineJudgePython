# backend/app/utils/ast_utils.py

import ast
import hashlib
import re
from typing import Dict, List, Set, Tuple, Optional, Any
from collections import defaultdict
import logging

# Try to import astunparse, fallback to custom unparser if not available
try:
    import astunparse
    HAS_ASTUNPARSE = True
except ImportError:
    HAS_ASTUNPARSE = False
    # Use built-in ast.unparse if available (Python 3.9+)
    if hasattr(ast, 'unparse'):
        astunparse = ast
        HAS_ASTUNPARSE = True
    else:
        # Create a simple fallback
        class SimpleUnparse:
            @staticmethod
            def unparse(tree):
                return str(tree)
        astunparse = SimpleUnparse()
        HAS_ASTUNPARSE = True  # Use our simple fallback

logger = logging.getLogger(__name__)


# ================= UNPARSING UTILITIES =================

def unparse_ast(tree: ast.AST) -> str:
    """Convert AST back to source code."""
    if HAS_ASTUNPARSE:
        if hasattr(astunparse, 'unparse'):
            try:
                return astunparse.unparse(tree)
            except Exception as e:
                logger.warning(f"astunparse failed: {e}")
                pass
        elif hasattr(astunparse, 'dump'):
            return astunparse.dump(tree, indent=2)
    
    # Last resort: use built-in unparse if available (Python 3.9+)
    if hasattr(ast, 'unparse'):
        try:
            return ast.unparse(tree)
        except Exception as e:
            logger.warning(f"ast.unparse failed: {e}")
    
    # Fallback: return a simple representation
    return f"<AST: {tree.__class__.__name__}>"


class ASTNormalizer(ast.NodeTransformer):
    """
    Normalize AST for plagiarism detection.
    
    This transformer:
    1. Renames all variables to generic names
    2. Removes constant values (replaces with placeholders)
    3. Normalizes function names
    4. Removes comments and docstrings
    5. Standardizes code structure
    """
    
    def __init__(self):
        self.var_counter = 0
        self.var_mapping = {}
        self.func_counter = 0
        self.func_mapping = {}
        self.arg_counter = 0
        self.arg_mapping = {}
        self.class_counter = 0
        self.class_mapping = {}
    
    def reset(self):
        """Reset all counters and mappings."""
        self.var_counter = 0
        self.var_mapping = {}
        self.func_counter = 0
        self.func_mapping = {}
        self.arg_counter = 0
        self.arg_mapping = {}
        self.class_counter = 0
        self.class_mapping = {}
    
    def _normalize_name(self, name: str, mapping: Dict, prefix: str) -> str:
        """Normalize a name using the given mapping."""
        if name not in mapping:
            mapping[name] = f"{prefix}_{self.var_counter}"
            self.var_counter += 1
        return mapping[name]
    
    def _normalize_var_name(self, name: str) -> str:
        """Normalize variable name."""
        return self._normalize_name(name, self.var_mapping, "var")
    
    def _normalize_func_name(self, name: str) -> str:
        """Normalize function name."""
        return self._normalize_name(name, self.func_mapping, "func")
    
    def _normalize_class_name(self, name: str) -> str:
        """Normalize class name."""
        return self._normalize_name(name, self.class_mapping, "class")
    
    def _normalize_arg_name(self, name: str) -> str:
        """Normalize argument name."""
        return self._normalize_name(name, self.arg_mapping, "arg")
    
    # ================= VISIT METHODS =================
    
    def visit_Name(self, node: ast.Name) -> ast.Name:
        """Normalize variable names."""
        if isinstance(node.ctx, (ast.Store, ast.Load, ast.Del)):
            node.id = self._normalize_var_name(node.id)
        return node
    
    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.FunctionDef:
        """Normalize function names."""
        node.name = self._normalize_func_name(node.name)
        self.generic_visit(node)
        return node
    
    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> ast.AsyncFunctionDef:
        """Normalize async function names."""
        node.name = self._normalize_func_name(node.name)
        self.generic_visit(node)
        return node
    
    def visit_ClassDef(self, node: ast.ClassDef) -> ast.ClassDef:
        """Normalize class names."""
        node.name = self._normalize_class_name(node.name)
        self.generic_visit(node)
        return node
    
    def visit_arguments(self, node: ast.arguments) -> ast.arguments:
        """Normalize argument names."""
        # Normalize positional args
        for arg in node.args:
            if isinstance(arg, ast.arg):
                arg.arg = self._normalize_arg_name(arg.arg)
        
        # Normalize kwonlyargs
        for arg in node.kwonlyargs:
            if isinstance(arg, ast.arg):
                arg.arg = self._normalize_arg_name(arg.arg)
        
        # Normalize vararg
        if node.vararg:
            node.vararg.arg = self._normalize_arg_name(node.vararg.arg)
        
        # Normalize kwarg
        if node.kwarg:
            node.kwarg.arg = self._normalize_arg_name(node.kwarg.arg)
        
        # Normalize posonlyargs (Python 3.8+)
        if hasattr(node, 'posonlyargs'):
            for arg in node.posonlyargs:
                if isinstance(arg, ast.arg):
                    arg.arg = self._normalize_arg_name(arg.arg)
        
        return node
    
    def visit_Constant(self, node: ast.Constant) -> ast.Constant:
        """Replace constants with placeholders."""
        if isinstance(node.value, (int, float, complex)):
            node.value = 0
        elif isinstance(node.value, str):
            node.value = ""
        elif isinstance(node.value, bool):
            pass  # Keep boolean values
        elif node.value is None:
            pass  # Keep None
        return node
    
    # ================= COMPATIBILITY FOR OLDER PYTHON =================
    
    def visit_Num(self, node) -> ast.Constant:
        """Handle old-style numbers (Python < 3.8)."""
        return ast.Constant(value=0)
    
    def visit_Str(self, node) -> ast.Constant:
        """Handle old-style strings (Python < 3.8)."""
        return ast.Constant(value="")
    
    def visit_NameConstant(self, node) -> ast.Constant:
        """Handle old-style NameConstant (Python < 3.8)."""
        return ast.Constant(value=node.value)
    
    def visit_Bytes(self, node) -> ast.Constant:
        """Handle bytes literals."""
        return ast.Constant(value=b"")
    
    # ================= COLLECTIONS =================
    
    def visit_List(self, node: ast.List) -> ast.List:
        self.generic_visit(node)
        return node
    
    def visit_Dict(self, node: ast.Dict) -> ast.Dict:
        self.generic_visit(node)
        return node
    
    def visit_Tuple(self, node: ast.Tuple) -> ast.Tuple:
        self.generic_visit(node)
        return node
    
    def visit_Set(self, node: ast.Set) -> ast.Set:
        self.generic_visit(node)
        return node
    
    # ================= COMPREHENSIONS =================
    
    def visit_ListComp(self, node: ast.ListComp) -> ast.ListComp:
        self.generic_visit(node)
        return node
    
    def visit_DictComp(self, node: ast.DictComp) -> ast.DictComp:
        self.generic_visit(node)
        return node
    
    def visit_SetComp(self, node: ast.SetComp) -> ast.SetComp:
        self.generic_visit(node)
        return node
    
    def visit_GeneratorExp(self, node: ast.GeneratorExp) -> ast.GeneratorExp:
        self.generic_visit(node)
        return node
    
    # ================= OPERATORS =================
    
    def visit_BinOp(self, node: ast.BinOp) -> ast.BinOp:
        self.generic_visit(node)
        return node
    
    def visit_Compare(self, node: ast.Compare) -> ast.Compare:
        self.generic_visit(node)
        return node
    
    def visit_BoolOp(self, node: ast.BoolOp) -> ast.BoolOp:
        self.generic_visit(node)
        return node
    
    def visit_UnaryOp(self, node: ast.UnaryOp) -> ast.UnaryOp:
        self.generic_visit(node)
        return node
    
    # ================= CONTROL FLOW =================
    
    def visit_If(self, node: ast.If) -> ast.If:
        self.generic_visit(node)
        return node
    
    def visit_For(self, node: ast.For) -> ast.For:
        self.generic_visit(node)
        return node
    
    def visit_While(self, node: ast.While) -> ast.While:
        self.generic_visit(node)
        return node
    
    def visit_Try(self, node: ast.Try) -> ast.Try:
        self.generic_visit(node)
        return node
    
    def visit_With(self, node: ast.With) -> ast.With:
        self.generic_visit(node)
        return node
    
    # ================= PYTHON 3.10+ FEATURES =================
    
    def visit_Match(self, node) -> ast.Match:
        """Normalize match statements (Python 3.10+)."""
        self.generic_visit(node)
        return node
    
    def visit_MatchValue(self, node):
        self.generic_visit(node)
        return node
    
    def visit_MatchSingleton(self, node):
        return node
    
    def visit_MatchSequence(self, node):
        self.generic_visit(node)
        return node
    
    def visit_MatchMapping(self, node):
        self.generic_visit(node)
        return node
    
    def visit_MatchClass(self, node):
        self.generic_visit(node)
        return node
    
    def visit_MatchStar(self, node):
        return node
    
    def visit_MatchAs(self, node):
        if node.name:
            node.name = self._normalize_var_name(node.name)
        return node
    
    def visit_MatchOr(self, node):
        self.generic_visit(node)
        return node
    
    # ================= WALRUS OPERATOR (Python 3.8+) =================
    
    def visit_NamedExpr(self, node: ast.NamedExpr) -> ast.NamedExpr:
        self.generic_visit(node)
        return node


# ================= NORMALIZATION FUNCTIONS =================

def normalize_code(code: str) -> str:
    """
    Normalize Python code to a standard form for plagiarism detection.
    """
    if not code or not code.strip():
        return ""
    
    try:
        tree = ast.parse(code)
        normalizer = ASTNormalizer()
        normalized_tree = normalizer.visit(tree)
        ast.fix_missing_locations(normalized_tree)
        normalized_code = unparse_ast(normalized_tree)
        normalized_code = remove_comments(normalized_code)
        normalized_code = normalize_whitespace(normalized_code)
        return normalized_code
        
    except SyntaxError as e:
        logger.debug(f"Syntax error in code: {e}")
        return ""
    except Exception as e:
        logger.error(f"Error normalizing code: {e}")
        return ""


def remove_comments(code: str) -> str:
    """Remove comments from Python code."""
    lines = []
    for line in code.split('\n'):
        in_string = False
        quote_char = None
        result = []
        i = 0
        while i < len(line):
            char = line[i]
            if char in ('"', "'") and (i == 0 or line[i-1] != '\\'):
                if not in_string:
                    in_string = True
                    quote_char = char
                elif char == quote_char:
                    in_string = False
                result.append(char)
            elif char == '#' and not in_string:
                break
            else:
                result.append(char)
            i += 1
        
        line = ''.join(result)
        if line.strip():
            lines.append(line)
    
    return '\n'.join(lines)


def normalize_whitespace(code: str) -> str:
    """Normalize whitespace in code."""
    code = re.sub(r'[ \t]+', ' ', code)
    code = re.sub(r'\s+([\(\[\{\)\]\}])', r'\1', code)
    code = re.sub(r'([\(\[\{\)\]\}])\s+', r'\1', code)
    code = re.sub(r'\n\s*\n', '\n', code)
    code = re.sub(r'\s+:', ':', code)
    return code.strip()


def get_ast_hash(code: str) -> str:
    """Generate a hash from the normalized AST."""
    normalized = normalize_code(code)
    if not normalized:
        return ""
    return hashlib.sha256(normalized.encode()).hexdigest()


def get_structure_signature(code: str) -> str:
    """Extract structure signature (node types only)."""
    if not code:
        return ""
    
    try:
        tree = ast.parse(code)
        
        def get_node_type(node) -> str:
            return node.__class__.__name__
        
        def traverse(node) -> List[str]:
            result = [get_node_type(node)]
            for child in ast.iter_child_nodes(node):
                result.extend(traverse(child))
            return result
        
        signature = '|'.join(traverse(tree))
        return signature
        
    except SyntaxError:
        return ""
    except Exception as e:
        logger.error(f"Error getting structure signature: {e}")
        return ""


def get_token_sequence(code: str) -> List[str]:
    """Extract token sequence from code."""
    import tokenize
    from io import StringIO
    
    tokens = []
    try:
        token_gen = tokenize.generate_tokens(StringIO(code).readline)
        for toknum, tokval, _, _, _ in token_gen:
            if toknum not in [
                tokenize.COMMENT, tokenize.NL, 
                tokenize.INDENT, tokenize.DEDENT,
                tokenize.ENCODING
            ]:
                if tokval and tokval.strip():
                    tokens.append(tokval)
    except Exception as e:
        logger.debug(f"Tokenization error: {e}")
    
    return tokens


# ================= SIMILARITY CALCULATIONS =================

def calculate_similarity(code1: str, code2: str, method: str = "ast") -> float:
    """Calculate similarity between two code snippets."""
    if not code1 or not code2:
        return 0.0
    
    if code1 == code2:
        return 1.0
    
    if method == "ast":
        return _calculate_ast_similarity(code1, code2)
    elif method == "token":
        return _calculate_token_similarity(code1, code2)
    elif method == "structure":
        return _calculate_structure_similarity(code1, code2)
    else:
        raise ValueError(f"Unknown method: {method}")


def _calculate_ast_similarity(code1: str, code2: str) -> float:
    """Calculate similarity using normalized AST."""
    norm1 = normalize_code(code1)
    norm2 = normalize_code(code2)
    
    if not norm1 or not norm2:
        return 0.0
    
    from difflib import SequenceMatcher
    return SequenceMatcher(None, norm1, norm2).ratio()


def _calculate_token_similarity(code1: str, code2: str) -> float:
    """Calculate similarity using token-based approach."""
    tokens1 = get_token_sequence(code1)
    tokens2 = get_token_sequence(code2)
    
    if not tokens1 or not tokens2:
        return 0.0
    
    set1 = set(tokens1)
    set2 = set(tokens2)
    intersection = len(set1 & set2)
    union = len(set1 | set2)
    
    return intersection / union if union > 0 else 0.0


def _calculate_structure_similarity(code1: str, code2: str) -> float:
    """Calculate similarity using structure signatures."""
    sig1 = get_structure_signature(code1)
    sig2 = get_structure_signature(code2)
    
    if not sig1 or not sig2:
        return 0.0
    
    from difflib import SequenceMatcher
    return SequenceMatcher(None, sig1, sig2).ratio()


def calculate_ast_similarity(code1: str, code2: str) -> float:
    """Alias for _calculate_ast_similarity."""
    return _calculate_ast_similarity(code1, code2)


def calculate_text_similarity(code1: str, code2: str) -> float:
    """Calculate text-based similarity using difflib."""
    if not code1 or not code2:
        return 0.0
    
    from difflib import SequenceMatcher
    # Normalize before comparison
    norm1 = normalize_whitespace(remove_comments(code1))
    norm2 = normalize_whitespace(remove_comments(code2))
    return SequenceMatcher(None, norm1, norm2).ratio()


def detect_plagiarism_pair(code1: str, code2: str, threshold: float = 0.7) -> Tuple[bool, float]:
    """Check if two code snippets are plagiarized."""
    similarity = calculate_ast_similarity(code1, code2)
    return similarity >= threshold, similarity


def get_similarity_report(code1: str, code2: str) -> Dict[str, Any]:
    """Generate detailed similarity report."""
    ast_similarity = _calculate_ast_similarity(code1, code2)
    token_similarity = _calculate_token_similarity(code1, code2)
    structure_similarity = _calculate_structure_similarity(code1, code2)
    
    avg_similarity = (ast_similarity * 0.6 + token_similarity * 0.2 + structure_similarity * 0.2)
    
    if avg_similarity >= 0.85:
        level = "very_high"
    elif avg_similarity >= 0.7:
        level = "high"
    elif avg_similarity >= 0.5:
        level = "medium"
    elif avg_similarity >= 0.3:
        level = "low"
    else:
        level = "none"
    
    return {
        "ast_similarity": round(ast_similarity, 4),
        "token_similarity": round(token_similarity, 4),
        "structure_similarity": round(structure_similarity, 4),
        "average_similarity": round(avg_similarity, 4),
        "similarity_percentage": round(avg_similarity * 100, 2),
        "level": level,
        "is_plagiarized": avg_similarity >= 0.7,
        "recommendation": _get_recommendation(level)
    }


def _get_recommendation(level: str) -> str:
    """Get recommendation based on plagiarism level."""
    recommendations = {
        "very_high": "Strong evidence of plagiarism. Review required.",
        "high": "Significant similarity detected. Further review recommended.",
        "medium": "Moderate similarity. May need investigation.",
        "low": "Low similarity. Likely not plagiarized.",
        "none": "No significant similarity detected."
    }
    return recommendations.get(level, "Unknown level.")


__all__ = [
    "ASTNormalizer",
    "normalize_code",
    "remove_comments",
    "normalize_whitespace",
    "get_ast_hash",
    "get_structure_signature",
    "get_token_sequence",
    "calculate_similarity",
    "calculate_ast_similarity",
    "calculate_text_similarity",
    "detect_plagiarism_pair",
    "get_similarity_report",
    "_calculate_ast_similarity",
    "_calculate_token_similarity",
    "_calculate_structure_similarity",
    "unparse_ast",
]


print("=" * 60)
print("✅ AST UTILS LOADED SUCCESSFULLY")
print(f"   astunparse available: {HAS_ASTUNPARSE}")
print("=" * 60)