from core.filter import filter_processor, GigEntry
from core.config_manager import config_manager, UserPreferences

def test_filtering():
    print("Testing Filtering...")
    
    # Setup mock user
    user_id = "test_user"
    prefs = UserPreferences(
        skills=["python", "solidity"],
        remote_only=True,
        enabled_sources=["test"],
        delivery_channels=["telegram"],
        niches=["backend"],
        keywords=["remote"],
    )
    config_manager.config.users[user_id] = prefs
    
    # Mock entry 1: Matches
    entry1 = GigEntry(
        source="Test",
        content="Looking for a Python developer for a remote gig!",
        link="http://test.com/1",
        timestamp="2026-02-11T00:00:00Z"
    )
    
    # Mock entry 2: Doesn't match (wrong skill)
    entry2 = GigEntry(
        source="Test",
        content="Hiring Java developer",
        link="http://test.com/2",
        timestamp="2026-02-11T00:00:00Z"
    )
    
    # Mock entry 3: Duplicate
    entry3 = GigEntry(
        source="Test",
        content="Looking for a Python developer for a remote gig!",
        link="http://test.com/1",
        timestamp="2026-02-11T00:00:00Z"
    )

    assert filter_processor.matches_user_prefs(entry1, prefs) is True
    assert filter_processor.matches_user_prefs(entry2, prefs) is False
    assert filter_processor.is_duplicate(entry3.content) is True

if __name__ == "__main__":
    test_filtering()
