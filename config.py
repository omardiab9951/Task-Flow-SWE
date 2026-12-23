import os
from pathlib import Path
SECRET_KEY = os.environ.get('SECRET_KEY')
DATABASE_PATH = os.environ.get('TASKFLOW_DATABASE', str(Path(__file__).parent / 'instance' / 'taskflow.db'))
SESSION_COOKIE_SECURE = False
