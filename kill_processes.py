import subprocess

def get_pid_on_port(port):
    """Returns the PID of the process listening on the specified port."""
    try:
        result = subprocess.check_output(["lsof", "-ti", f"tcp:{port}"])
        return result.decode().strip()
    except subprocess.CalledProcessError:
        return None

def kill_process(pid):
    """Kills the process with the specified PID."""
    try:
        subprocess.run(["kill", "-9", pid], check=True)
        print(f"Killed process {pid}")
    except subprocess.CalledProcessError as e:
        print(f"Failed to kill process {pid}: {e}")

def main():
    for port in range(8050, 8056):  # 8050 to 8055 inclusive
        print(f"Checking port {port}...")
        pid = get_pid_on_port(port)
        if pid:
            print(f"Port {port} is in use by PID {pid}. Killing...")
            kill_process(pid)
        else:
            print(f"No process found on port {port}.")

if __name__ == "__main__":
    main()