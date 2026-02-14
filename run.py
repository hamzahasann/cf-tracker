import subprocess
import sys
import time
import os
import signal
import threading

def run_fastapi():
    print("Starting FastAPI backend...")
    return subprocess.Popen(
        ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True
    )

def run_streamlit():
    print("Starting Streamlit frontend...")
    return subprocess.Popen(
        ["streamlit", "run", "streamlit_app.py", "--server.port", "8501", "--server.address", "0.0.0.0"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True
    )

def print_output(process, prefix):
    for line in iter(process.stdout.readline, ''):
        print(f"{prefix}: {line.strip()}")
        if not line:
            break

def main():
    try:
        # Start backend
        backend_process = run_fastapi()
        backend_thread = threading.Thread(target=print_output, args=(backend_process, "Backend"))
        backend_thread.daemon = True
        backend_thread.start()
        
        # Give the backend some time to start
        time.sleep(2)
        
        # Start frontend
        frontend_process = run_streamlit()
        frontend_thread = threading.Thread(target=print_output, args=(frontend_process, "Frontend"))
        frontend_thread.daemon = True
        frontend_thread.start()
        
        print("\n========================================")
        print("Services started:")
        print("* FastAPI backend: http://localhost:8000")
        print("* Streamlit frontend: http://localhost:8501")
        print("========================================")
        print("Press Ctrl+C to stop both services")
        
        # Keep the script running
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\nShutting down services...")
        backend_process.send_signal(signal.SIGINT)
        frontend_process.send_signal(signal.SIGINT)
        backend_process.wait()
        frontend_process.wait()
        print("Services stopped.")
        sys.exit(0)

if __name__ == "__main__":
    main() 