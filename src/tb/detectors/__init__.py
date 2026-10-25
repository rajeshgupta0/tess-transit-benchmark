from .bls import BLS
from .tls import TLS
from .ml_a import MLA
REGISTRY = {"bls": BLS, "tls": TLS, "ml_a": MLA}
