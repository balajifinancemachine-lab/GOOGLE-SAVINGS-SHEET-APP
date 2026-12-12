"""
Local Google Apps Script Test Runner for Dilip Finance Pro.
Launches local_gas_server.js (Code.gs + Index.html) and opens the browser.

Usage:
    python FINANCE/run_local_appscript.py [--port 8787] [--clean] [--reset] [--no-browser]
"""
import argparse
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import webbrowser


def main():
    parser = argparse.ArgumentParser(description="Run Dilip Finance Pro Apps Script locally")
    parser.add_argument("--port", type=int, default=8787)
    parser.add_argument("--clean", action="store_true", help="Start with an empty 0-loan Sheet DB")
    parser.add_argument("--reset", action="store_true", help="Reset persisted local_gas_db.json")
    parser.add_argument("--no-browser", action="store_true", help="Do not auto-open browser")
    args = parser.parse_args()

    node_bin = shutil.which("node")
    if not node_bin:
        print("ERROR: Node.js is required to run Code.gs locally.", file=sys.stderr)
        sys.exit(1)

    finance_dir = os.path.dirname(os.path.abspath(__file__))
    server_js = os.path.join(finance_dir, "local_gas_server.js")
    cmd = [node_bin, server_js, "--port", str(args.port)]
    if args.clean:
        cmd.append("--clean")
    if args.reset:
        cmd.append("--reset")

    proc = subprocess.Popen(cmd, cwd=finance_dir)
    url = f"http://127.0.0.1:{args.port}/"
    try:
        for _ in range(30):
            try:
                with urllib.request.urlopen(f"{url}_gas_status", timeout=1) as resp:
                    if resp.status == 200:
                        break
            except OSError:
                time.sleep(0.2)
        if not args.no_browser:
            webbrowser.open(url)
        proc.wait()
    except KeyboardInterrupt:
        print("\nStopping local Apps Script server...")
        proc.terminate()
        proc.wait(timeout=5)


if __name__ == "__main__":
    main()
