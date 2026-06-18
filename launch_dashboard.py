"""
launch_dashboard.py
───────────────────
One-command launcher for the IPL Analytics Web Dashboard.

Steps it performs:
  1. Runs generate_data.py to create fresh JSON data files
  2. Starts Python's built-in HTTP server (no Flask/Django needed)
  3. Opens the dashboard in your default browser

Usage:
    python launch_dashboard.py
"""

import os
import sys
import subprocess
import webbrowser
import time

PORT = 8000

def main():
    base       = os.path.dirname(os.path.abspath(__file__))
    python     = sys.executable
    gen_script = os.path.join(base, 'Python', 'generate_data.py')
    dash_dir   = os.path.join(base, 'Dashboard')

    print("=" * 50)
    print("   IPL Cricket Analytics - Web Dashboard")
    print("=" * 50)

    print("\n[1/3] Generating data from IPL dataset...")
    try:
        subprocess.run([python, gen_script], check=True)
    except subprocess.CalledProcessError:
        print("ERROR: Data generation failed. Check Dataset/IPL.csv exists.")
        sys.exit(1)

    print(f"\n[2/3] Starting HTTP server on port {PORT}...")
    server = subprocess.Popen(
        [python, '-m', 'http.server', str(PORT)],
        cwd=dash_dir,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    time.sleep(1.5)

    url = f'http://localhost:{PORT}'
    print(f"\n[3/3] Opening browser: {url}")
    webbrowser.open(url)

    print(f"\n  Dashboard is live at: {url}")
    print("  Press Ctrl+C to stop the server.\n")

    try:
        server.wait()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        server.terminate()

if __name__ == '__main__':
    main()
