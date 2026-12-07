# Test-only environment, imported before any src module reads Settings.
# CORS origins come only from .env, so give the test app one explicitly.

import os

os.environ["CORS_ALLOW_ORIGINS"] = "http://localhost:3001"
