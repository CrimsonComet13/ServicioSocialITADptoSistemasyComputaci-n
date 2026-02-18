import unittest
import os
import sys

# Add project root to path to ensure app module is found
sys.path.append(os.getcwd())

if __name__ == "__main__":
    print("Running Service Social System Test Suite...")
    loader = unittest.TestLoader()
    start_dir = 'tests'
    suite = loader.discover(start_dir)

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    if result.wasSuccessful():
        print("\nSUCCESS: All tests passed!")
        sys.exit(0)
    else:
        print("\nFAILURE: Some tests failed.")
        sys.exit(1)
