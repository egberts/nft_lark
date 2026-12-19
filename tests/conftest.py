import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def pytest_addoption(parser):
    parser.addoption("--oracle", action="store_true", help="also compare case expectations with the installed nft")

def pytest_configure(config):
    config.addinivalue_line("markers", "oracle: compares against the installed nft binary")
