"""METROMAPS - draw the Paris metro lines from memory.

Run: python main.py
"""

import sys

from metro_model import MetroNetwork, MetroDataError
from gui import MetroApp


def main():
    try:
        network = MetroNetwork.from_json()
    except MetroDataError as err:
        print(f"Error: {err}")
        sys.exit(1)
    MetroApp(network).run()


if __name__ == "__main__":
    main()
