import os
from dotenv import load_dotenv

load_dotenv()

APP_NAME = os.getenv("APP_NAME", "Twiggy Genie")
DEBUG = os.getenv("DEBUG", "False").lower() == "true"