# backend/app/api/v1/__init__.py

from fastapi import APIRouter

from . import auth, problems, submissions, plagiarism, users, stats, admin, websocket

api_router = APIRouter()

# Register HTTP routers
# LƯU Ý: Các router con đã có prefix riêng trong file của chúng
# Nên khi include, để prefix="" để tránh trùng lặp

api_router.include_router(auth.router, tags=["Authentication"])      # auth.router đã có prefix="/auth"
api_router.include_router(users.router, tags=["Users"])              # users.router đã có prefix="/users"
api_router.include_router(problems.router, tags=["Problems"])        # problems.router đã có prefix="/problems"
api_router.include_router(submissions.router, tags=["Submissions"])  # submissions.router đã có prefix="/submissions"
api_router.include_router(plagiarism.router, tags=["Plagiarism"])    # plagiarism.router đã có prefix="/plagiarism"
api_router.include_router(stats.router, tags=["Stats"])              # stats.router đã có prefix="/stats"
api_router.include_router(admin.router, tags=["Admin"])              # admin.router đã có prefix="/admin"

# WebSocket routes are handled separately in main.py
# because they require special handling
# websocket.router will be added directly in main.py

# Export router
__all__ = ["api_router", "websocket"]


# ================= DEBUG: In ra tất cả routes đã đăng ký =================
def print_all_routes():
    """Helper function to print all registered routes (for debugging)"""
    print("\n" + "=" * 70)
    print("📋 ALL REGISTERED API ROUTES")
    print("=" * 70)
    
    routes = []
    for route in api_router.routes:
        if hasattr(route, "path") and hasattr(route, "methods"):
            methods = list(route.methods) if route.methods else ["ANY"]
            routes.append(f"  {', '.join(methods):10} {route.path}")
    
    for route in sorted(routes):
        print(route)
    
    print("=" * 70)
    print(f"✅ Total HTTP routes registered: {len(api_router.routes)}")
    print("=" * 70 + "\n")


# Uncomment để debug khi cần
# print_all_routes()