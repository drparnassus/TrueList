"""AWS Lambda entrypoint. Mangum adapts Function URL events to FastAPI."""

from mangum import Mangum

from app.main import app

handler = Mangum(app, lifespan="auto")
