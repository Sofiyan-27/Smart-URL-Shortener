from slowapi import Limiter
from slowapi.util import get_remote_address

# Configure rate limiter based on the remote IP address
limiter = Limiter(key_func=get_remote_address)
