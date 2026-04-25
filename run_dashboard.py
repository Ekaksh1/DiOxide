"""
DiOxide Dashboard Launcher

Launches both the Vite frontend development server and the Flask AI DJ backend
server in a single terminal window. Handles graceful shutdown of both processes
when Ctrl+C is pressed.

Usage:
    python run_dashboard.py
"""

import subprocess
import webbrowser
import time
import sys
import os
from pathlib import Path

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # dotenv will be loaded by config.py if needed
    pass

def run_dashboard():
    """
    Launch DiOxide with both frontend and backend servers.

    Starts the Vite development server and Flask AI DJ backend server as
    separate processes. Opens the browser to the frontend URL and monitors
    both processes until user interruption (Ctrl+C).

    Handles graceful shutdown of both processes on Ctrl+C or error.
    """
    print("--- DiOxide Launcher (Frontend + Backend) ---")

    # Get the project root directory (current directory)
    project_root = os.path.dirname(os.path.abspath(__file__))
    os.chdir(project_root)

    print(f"Project path: {project_root}")

    # Determine Python executable
    python_exe = 'python.exe' if os.name == 'nt' else 'python'
    venv_path = os.path.join(project_root, '.venv', 'Scripts', python_exe)
    if not os.path.exists(venv_path):
        venv_path = sys.executable
    print(f"Using Python: {venv_path}")

    # Set environment for backend
    backend_env = os.environ.copy()
    backend_env['FLASK_ENV'] = os.getenv('FLASK_ENV', 'development')
    backend_env['PYTHONPATH'] = os.path.join(project_root, 'backend')

    backend_process = None
    frontend_process = None

    try:
        # Start the AI DJ backend server in the background
        print("\n[1/2] Starting AI DJ Backend Server...")
        backend_cmd = [venv_path, str(Path(project_root) / 'backend' / 'ai_dj_server.py')]
        backend_process = subprocess.Popen(
            backend_cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
            cwd=os.path.join(project_root, 'backend'),
            env=backend_env
        )
        print(f"✓ Backend process started (PID: {backend_process.pid})")

        # Give the backend a moment to start
        time.sleep(2)

        # Start the Vite development server
        print("[2/2] Starting Vite Development Server...")
        frontend_cwd = os.path.join(project_root, 'frontend')
        frontend_process = subprocess.Popen(
            ["npm", "run", "dev"],
            shell=True if os.name == 'nt' else False,
            cwd=frontend_cwd
        )
        print(f"✓ Frontend process started (PID: {frontend_process.pid})")

        # Give the frontend server a few seconds to initialize
        time.sleep(3)

        # Open the dashboard in the default browser
        frontend_url = os.getenv('FRONTEND_URL', 'http://localhost:5173')
        print(f"\nOpening browser at {frontend_url}...")
        webbrowser.open(frontend_url)

        backend_url = os.getenv('BACKEND_URL', 'http://localhost:5000')
        print("\n" + "="*60)
        print("✓ DiOxide is Running!")
        print("="*60)
        print(f"Frontend: {frontend_url}")
        print(f"Backend:  {backend_url}")
        print("Press Ctrl+C to stop both servers.")
        print("="*60 + "\n")

        # Monitor both processes
        while True:
            if frontend_process and frontend_process.poll() is not None:
                print("Frontend process exited")
                break
            if backend_process and backend_process.poll() is not None:
                print("Backend process exited")
                break
            time.sleep(0.5)

    except KeyboardInterrupt:
        print("\n\nStopping DiOxide (Frontend + Backend)...")

        # Terminate backend
        if backend_process:
            try:
                if os.name == 'nt':
                    subprocess.run(["taskkill", "/F", "/T", "/PID", str(backend_process.pid)],
                                 capture_output=True, timeout=2, check=False)
                else:
                    backend_process.terminate()
                    backend_process.wait(timeout=2)
            except (subprocess.TimeoutExpired, OSError):
                pass

        # Terminate frontend
        if frontend_process:
            try:
                if os.name == 'nt':
                    subprocess.run(["taskkill", "/F", "/T", "/PID", str(frontend_process.pid)],
                                 capture_output=True, timeout=2, check=False)
                else:
                    frontend_process.terminate()
                    frontend_process.wait(timeout=2)
            except (subprocess.TimeoutExpired, OSError):
                pass

        print("✓ DiOxide shut down.")

    except Exception as e:  # pylint: disable=broad-except
        print(f"\nAn error occurred: {e}")
        print("Please make sure npm is installed and your environment is configured correctly.")

        # Cleanup on error
        if backend_process:
            backend_process.terminate()
        if frontend_process:
            frontend_process.terminate()

if __name__ == "__main__":
    run_dashboard()
