import sys

from secret_holder.app import run

if __name__ == "__main__":
    exit_code = run()
    sys.exit(exit_code)
