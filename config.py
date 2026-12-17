import os
from datetime import timezone, timedelta
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

OFFSET = timezone(timedelta(hours=+1))

# Paths
BASE_DIR = Path(__file__).resolve().parent
PICS_DIR = BASE_DIR / "pics"

# Database configuration
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "uniluassist")

# Default building abbreviations
BUILDING_ABBR = {
    "Maison du Savoir": "MSA",
    "Maison des Sciences Humaines": "MSH",
    "Maison du Nombre": "MNO",
    "Campus Kirchberg": "CK",
    "Campus Limpertsberg": "CL",
    "Externe": "EXT",
}

COURSES = {
    "0011C4367": {
        "name": "Analysis",
        "code": "F1_BAINFOR-6",
        "type": "CM"
    },
    "0011C4368": {
        "name": "Discrete Mathematics 1",
        "code": "F1_BAINFOR-7",
        "type": "CM"
    },
    "0011C4369": {
        "name": "Linear Algebra 1",
        "code": "F1_BAINFOR-8",
        "type": "CM"
    },
    "0011C4370": {
        "name": "Programming Fundamentals 1",
        "code": "F1_BAINFOR-9",
        "type": "CM"
    },
    "0011C4371": {
        "name": "Introduction to Project Management",
        "code": "F1_BAINFOR-10",
        "type": "CM"
    },
    "0011C4669": {
        "name": "Web Development",
        "code": "F1_BAINFOR-59",
        "type": "CM"
    }
}
