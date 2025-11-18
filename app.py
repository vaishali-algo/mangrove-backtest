import sys
from pathlib import Path

# Add src directory to Python path to allow imports
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

from MangroveApp import create_app

app = create_app()

if __name__ == '__main__':
    print("Starting Flask server...")
    print("Server will be available at: http://localhost:8000")
    print("Press Ctrl+C to stop")
    print("-" * 40)
    
    # Running with debug=True is helpful for development to see detailed errors.
    app.run(debug=True, host='0.0.0.0', port=8000)
