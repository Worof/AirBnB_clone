#!/usr/bin/python3

import tests  # noqa: F401  (must come first)
import unittest
from io import StringIO
from unittest.mock import patch
from models.listing import AirBnBListing
from datetime import datetime


class TestAirBnBListing(unittest.TestCase):
    """Test cases for the AirBnBListing class."""

    def test_listing_creation(self):
        """Test that a listing is correctly created with given attributes."""
        name = "Test Listing"
        description = "Test Description"
        listing = AirBnBListing(name, description)
        self.assertEqual(listing.name, name)
        self.assertEqual(listing.description, description)
        self.assertTrue(isinstance(listing.id, str))
        self.assertTrue(isinstance(listing.created_at, datetime))

    def test_listing_display(self):
        """Test the display method of a listing."""
        listing = AirBnBListing("Test Display", "Display Description")
        with patch('sys.stdout', new=StringIO()) as f:
            self.assertIsNone(listing.display())
        self.assertIn("Name: Test Display", f.getvalue())
        self.assertIn(listing.id, f.getvalue())


if __name__ == '__main__':
    unittest.main()
