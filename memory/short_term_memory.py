"""Short-term memory implementation for storing recent city queries."""

from typing import List, Optional
from abc import ABC, abstractmethod


class MemoryInterface(ABC):
    """Abstract interface for memory implementations following Interface Segregation Principle."""
    
    @abstractmethod
    def add_city(self, city: str) -> None:
        """Add a city to memory."""
        pass
    
    @abstractmethod
    def get_last_city(self) -> Optional[str]:
        """Get the most recently accessed city."""
        pass
    
    @abstractmethod
    def get_all_cities(self) -> List[str]:
        """Get all cities in memory."""
        pass


class ShortTermMemory(MemoryInterface):
    """Short-term memory for storing recent city queries.
    
    Implements a FIFO queue with maximum capacity to store recently accessed cities.
    Most recent city is stored at index 0.
    
    Attributes:
        cities: List of city names in order of most recent access
        max_cities: Maximum number of cities to store
    """
    
    def __init__(self, max_cities: int = 5) -> None:
        """Initialize the short-term memory.
        
        Args:
            max_cities: Maximum number of cities to store in memory
            
        Raises:
            ValueError: If max_cities is less than 1
        """
        if max_cities < 1:
            raise ValueError("max_cities must be at least 1")
            
        self._cities: List[str] = []
        self._max_cities = max_cities

    def add_city(self, city: str) -> None:
        """Add a city to memory, moving it to the front if it already exists.
        
        Args:
            city: Name of the city to add
            
        Examples:
            >>> memory = ShortTermMemory(max_cities=3)
            >>> memory.add_city("Madrid")
            >>> memory.add_city("Barcelona")
            >>> memory.get_all_cities()
            ['barcelona', 'madrid']
        """
        if not city or not city.strip():
            return
            
        normalized_city = city.strip().lower()
        
        # Remove city if it already exists
        if normalized_city in self._cities:
            self._cities.remove(normalized_city)
            
        # Insert at the beginning (most recent)
        self._cities.insert(0, normalized_city)
        
        # Maintain maximum capacity
        if len(self._cities) > self._max_cities:
            self._cities.pop()

    def get_last_city(self) -> Optional[str]:
        """Get the most recently accessed city.
        
        Returns:
            Most recent city name or None if memory is empty
            
        Examples:
            >>> memory = ShortTermMemory()
            >>> memory.add_city("Madrid")
            >>> memory.get_last_city()
            'madrid'
        """
        return self._cities[0] if self._cities else None

    def get_all_cities(self) -> List[str]:
        """Get all cities in memory ordered by most recent access.
        
        Returns:
            Copy of cities list, most recent first
            
        Examples:
            >>> memory = ShortTermMemory()
            >>> memory.add_city("Madrid")
            >>> memory.add_city("Barcelona")
            >>> memory.get_all_cities()
            ['barcelona', 'madrid']
        """
        return self._cities.copy()
        
    def clear(self) -> None:
        """Clear all cities from memory."""
        self._cities.clear()
        
    def size(self) -> int:
        """Get current number of cities in memory.
        
        Returns:
            Number of cities stored
        """
        return len(self._cities)
        
    def is_empty(self) -> bool:
        """Check if memory is empty.
        
        Returns:
            True if no cities are stored, False otherwise
        """
        return len(self._cities) == 0
