"""Load project configuration relative to the project root, not the cwd."""

import configparser
import os
from pathlib import Path

config = configparser.ConfigParser()
BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = BASE_DIR / "config" / "ProjectConfig.ini"

config.read(CONFIG_PATH)