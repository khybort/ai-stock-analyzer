"""Time range value object"""
from datetime import datetime, timedelta
from typing import Optional
from enum import Enum


class TimeRangeType(str, Enum):
    """Time range types"""
    MINUTE = "minute"
    HOUR = "hour"
    DAY = "day"
    WEEK = "week"
    MONTH = "month"
    YEAR = "year"
    CUSTOM = "custom"


class TimeRange:
    """Time range value object"""
    
    def __init__(
        self,
        start: datetime,
        end: datetime,
        range_type: Optional[TimeRangeType] = None,
    ):
        if start >= end:
            raise ValueError("Start time must be before end time")
        
        # Check if range is too large (e.g., > 10 years)
        max_range = timedelta(days=3650)  # 10 years
        if (end - start) > max_range:
            raise ValueError("Time range exceeds maximum allowed duration")
        
        self._start = start
        self._end = end
        self._range_type = range_type or TimeRangeType.CUSTOM
    
    @classmethod
    def create(
        cls,
        range_type: TimeRangeType,
        end: Optional[datetime] = None,
    ) -> "TimeRange":
        """Create time range from type"""
        if end is None:
            end = datetime.utcnow()
        
        if range_type == TimeRangeType.MINUTE:
            start = end - timedelta(minutes=1)
        elif range_type == TimeRangeType.HOUR:
            start = end - timedelta(hours=1)
        elif range_type == TimeRangeType.DAY:
            start = end - timedelta(days=1)
        elif range_type == TimeRangeType.WEEK:
            start = end - timedelta(weeks=1)
        elif range_type == TimeRangeType.MONTH:
            start = end - timedelta(days=30)
        elif range_type == TimeRangeType.YEAR:
            start = end - timedelta(days=365)
        else:
            raise ValueError(f"Cannot create range for type: {range_type}")
        
        return cls(start, end, range_type)
    
    @property
    def start(self) -> datetime:
        """Get start time"""
        return self._start
    
    @property
    def end(self) -> datetime:
        """Get end time"""
        return self._end
    
    @property
    def range_type(self) -> TimeRangeType:
        """Get range type"""
        return self._range_type
    
    @property
    def duration(self) -> timedelta:
        """Get duration"""
        return self._end - self._start
    
    def contains(self, dt: datetime) -> bool:
        """Check if datetime is within range"""
        return self._start <= dt <= self._end
    
    def overlaps(self, other: "TimeRange") -> bool:
        """Check if ranges overlap"""
        return self._start <= other._end and self._end >= other._start
    
    def __eq__(self, other) -> bool:
        if not isinstance(other, TimeRange):
            return False
        return (
            self._start == other._start
            and self._end == other._end
            and self._range_type == other._range_type
        )
    
    def __hash__(self) -> int:
        return hash((self._start, self._end, self._range_type))
    
    def __repr__(self) -> str:
        return f"TimeRange({self._start}, {self._end}, {self._range_type})"

