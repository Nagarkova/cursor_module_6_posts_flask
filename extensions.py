from flask_sqlalchemy import SQLAlchemy
from flask_marshmallow import Marshmallow

# Initialize SQLAlchemy - connection pooling is configured via SQLALCHEMY_ENGINE_OPTIONS in config
db = SQLAlchemy()
ma = Marshmallow()
