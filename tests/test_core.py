"""
Tests for core data models (Building, Floor, Room, Wall)
"""

import pytest
from unittest.mock import MagicMock, patch
import sys

# Mock omni modules for testing outside Isaac Sim
sys.modules['omni'] = MagicMock()
sys.modules['omni.ui'] = MagicMock()
sys.modules['omni.ext'] = MagicMock()
sys.modules['omni.kit'] = MagicMock()
sys.modules['omni.kit.commands'] = MagicMock()
sys.modules['omni.usd'] = MagicMock()
sys.modules['pxr'] = MagicMock()
sys.modules['pxr.Usd'] = MagicMock()
sys.modules['pxr.UsdGeom'] = MagicMock()
sys.modules['pxr.Gf'] = MagicMock()


class TestPoint3D:
    """Tests for Point3D class"""
    
    def test_creation(self):
        from core import Point3D
        p = Point3D(1.0, 2.0, 3.0)
        assert p.x == 1.0
        assert p.y == 2.0
        assert p.z == 3.0
    
    def test_distance(self):
        from core import Point3D
        p1 = Point3D(0, 0, 0)
        p2 = Point3D(3, 4, 0)
        assert abs(p1.distance_to(p2) - 5.0) < 0.001


class TestWall:
    """Tests for Wall class"""
    
    def test_wall_length(self):
        from core import Wall, Point3D
        wall = Wall(
            start=Point3D(0, 0, 0),
            end=Point3D(5, 0, 0),
            height=2.8,
            thickness=0.2
        )
        assert abs(wall.length - 5.0) < 0.001
    
    def test_wall_area(self):
        from core import Wall, Point3D
        wall = Wall(
            start=Point3D(0, 0, 0),
            end=Point3D(5, 0, 0),
            height=2.8,
            thickness=0.2
        )
        assert abs(wall.area - 14.0) < 0.001  # 5 * 2.8


class TestRoom:
    """Tests for Room class"""
    
    def test_room_area(self):
        from core import Room, RoomType
        room = Room(
            boundary=[(0, 0), (10, 0), (10, 8), (0, 8)],
            room_type=RoomType.OFFICE
        )
        assert abs(room.area - 80.0) < 0.001
    
    def test_room_perimeter(self):
        from core import Room, RoomType
        room = Room(
            boundary=[(0, 0), (10, 0), (10, 8), (0, 8)],
            room_type=RoomType.OFFICE
        )
        assert abs(room.perimeter - 36.0) < 0.001  # 2*(10+8)


class TestFloor:
    """Tests for Floor class"""
    
    def test_floor_creation(self):
        from core import Floor
        floor = Floor(level=0, height=3.0, elevation=0.0)
        assert floor.level == 0
        assert floor.height == 3.0
        assert floor.elevation == 0.0
    
    def test_add_room(self):
        from core import Floor, Room, RoomType
        floor = Floor(level=0, height=3.0, elevation=0.0)
        room = floor.add_room(
            boundary=[(0, 0), (10, 0), (10, 8), (0, 8)],
            room_type=RoomType.OFFICE
        )
        assert len(floor.rooms) == 1
        assert room in floor.rooms


class TestBuilding:
    """Tests for Building class"""
    
    def test_building_creation(self):
        from core import Building
        building = Building(name="Test Building")
        assert building.name == "Test Building"
        assert len(building.floors) == 0
    
    def test_add_floor(self):
        from core import Building
        building = Building(name="Test Building")
        floor = building.add_floor(height=3.0)
        assert len(building.floors) == 1
        assert floor.height == 3.0
    
    def test_multiple_floors(self):
        from core import Building
        building = Building(name="Test Building")
        f1 = building.add_floor(height=3.0)
        f2 = building.add_floor(height=3.0)
        assert len(building.floors) == 2
        assert f1.elevation == 0.0
        assert f2.elevation == 3.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
