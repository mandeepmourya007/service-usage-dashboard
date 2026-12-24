from backend.api import serve
from backend.data import UsageRepository


if __name__ == "__main__":
    serve(UsageRepository())
