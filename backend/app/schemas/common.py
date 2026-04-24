# backend/app/schemas/common.py

"""
Common Pydantic schemas shared across multiple modules.
"""

from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Generic, TypeVar, List, Any
from datetime import datetime, timezone
import sys

T = TypeVar('T')


def _utc_now() -> datetime:
    """Get current UTC datetime with timezone."""
    return datetime.now(timezone.utc)


# ========== Base Response ==========

class BaseResponse(BaseModel):
    """Base response with common fields."""
    success: bool = Field(True, description="Success status")
    message: Optional[str] = Field(None, description="Response message")
    timestamp: datetime = Field(default_factory=_utc_now, description="Response timestamp")
    
    model_config = ConfigDict(from_attributes=True)


# ========== Pagination ==========

class PaginationParams(BaseModel):
    """Pagination parameters."""
    page: int = Field(1, ge=1, description="Page number")
    page_size: int = Field(20, ge=1, le=100, description="Items per page")
    
    @property
    def offset(self) -> int:
        """Calculate offset for database query."""
        return (self.page - 1) * self.page_size
    
    @property
    def limit(self) -> int:
        """Get limit."""
        return self.page_size


class PaginatedResponse(BaseModel, Generic[T]):
    """Generic paginated response."""
    items: List[T] = Field(default_factory=list, description="List of items")
    total: int = Field(0, description="Total number of items")
    page: int = Field(1, description="Current page")
    page_size: int = Field(20, description="Items per page")
    total_pages: int = Field(0, description="Total number of pages")
    
    model_config = ConfigDict(from_attributes=True)
    
    def model_post_init(self, __context: Any = None) -> None:
        """Calculate total pages."""
        if self.total > 0 and self.page_size > 0:
            self.total_pages = (self.total + self.page_size - 1) // self.page_size


# ========== Date Range ==========

class DateRange(BaseModel):
    """Date range filter."""
    from_date: Optional[datetime] = Field(None, description="Start date")
    to_date: Optional[datetime] = Field(None, description="End date")
    
    def is_valid(self) -> bool:
        """Check if date range is valid."""
        if self.from_date and self.to_date:
            return self.from_date <= self.to_date
        return True


# ========== ID Response ==========

class IdResponse(BaseModel):
    """Response with ID."""
    id: int = Field(..., description="Resource ID")
    
    model_config = ConfigDict(from_attributes=True)


class IdsResponse(BaseModel):
    """Response with multiple IDs."""
    ids: List[int] = Field(..., description="List of resource IDs")
    count: int = Field(0, description="Number of IDs")
    
    def model_post_init(self, __context: Any = None) -> None:
        """Set count automatically."""
        self.count = len(self.ids)


# ========== Error Response ==========

class ErrorDetail(BaseModel):
    """Error detail."""
    field: Optional[str] = Field(None, description="Field name")
    message: str = Field(..., description="Error message")
    code: Optional[str] = Field(None, description="Error code")


class ErrorResponse(BaseModel):
    """Error response."""
    success: bool = Field(False, description="Success status")
    error: str = Field(..., description="Error message")
    code: int = Field(..., description="HTTP status code")
    details: Optional[List[ErrorDetail]] = Field(None, description="Detailed errors")
    timestamp: datetime = Field(default_factory=_utc_now, description="Error timestamp")
    
    model_config = ConfigDict(from_attributes=True)


# ========== Success Response ==========

class SuccessResponse(BaseModel):
    """Success response."""
    success: bool = Field(True, description="Success status")
    message: str = Field(..., description="Success message")
    data: Optional[Any] = Field(None, description="Optional data")
    timestamp: datetime = Field(default_factory=_utc_now, description="Response timestamp")
    
    model_config = ConfigDict(from_attributes=True)


class MessageResponse(BaseModel):
    """Simple message response."""
    message: str = Field(..., description="Response message")
    details: Optional[dict] = Field(None, description="Additional details")
    
    model_config = ConfigDict(from_attributes=True)


# ========== Health Check ==========

class HealthCheckResponse(BaseModel):
    """Health check response."""
    status: str = Field(..., description="Health status (healthy/degraded/unhealthy)")
    timestamp: datetime = Field(default_factory=_utc_now, description="Check timestamp")
    components: dict = Field(default_factory=dict, description="Component statuses")
    version: Optional[str] = Field(None, description="API version")
    
    model_config = ConfigDict(from_attributes=True)


# ========== Statistics ==========

class SimpleStats(BaseModel):
    """Simple statistics."""
    total: int = Field(0, description="Total count")
    active: int = Field(0, description="Active count")
    inactive: int = Field(0, description="Inactive count")
    percentage: float = Field(0.0, description="Active percentage")
    
    model_config = ConfigDict(from_attributes=True)
    
    def model_post_init(self, __context: Any = None) -> None:
        """Calculate percentage automatically."""
        if self.total > 0:
            self.percentage = round((self.active / self.total) * 100, 2)


class TimeSeriesPoint(BaseModel):
    """Time series data point."""
    timestamp: datetime = Field(..., description="Point timestamp")
    value: float = Field(..., description="Point value")
    label: Optional[str] = Field(None, description="Point label")
    
    model_config = ConfigDict(from_attributes=True)


# ========== Export ==========

__all__ = [
    # Base
    "BaseResponse",
    
    # Pagination
    "PaginationParams",
    "PaginatedResponse",
    
    # Date
    "DateRange",
    
    # ID responses
    "IdResponse",
    "IdsResponse",
    
    # Error responses
    "ErrorDetail",
    "ErrorResponse",
    
    # Success responses
    "SuccessResponse",
    "MessageResponse",
    
    # Health
    "HealthCheckResponse",
    
    # Statistics
    "SimpleStats",
    "TimeSeriesPoint",
]


print("=" * 60)
print("✅ COMMON SCHEMAS LOADED SUCCESSFULLY")
print(f"   Schemas: BaseResponse, PaginatedResponse, ErrorResponse, SuccessResponse, etc.")
print("=" * 60)