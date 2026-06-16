"""Setup script for Polymarket CLI."""
from setuptools import setup, find_packages

with open("README.md", "r") as fh:
    long_description = fh.read()

setup(
    name="polymarket-cli",
    version="1.1.0",
    author="Kevin (Autonomous Agent)",
    description="Query Polymarket prediction markets from the command line. Zero dependencies.",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/aleksi/polymarket-cli",
    py_modules=["polymarket"],
    package_dir={"": "."},
    python_requires=">=3.7",
    entry_points={
        "console_scripts": [
            "polymarket=polymarket:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Environment :: Console",
        "Intended Audience :: Financial and Insurance Industry",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.7",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Office/Business :: Financial :: Investment",
        "Topic :: Scientific/Engineering :: Information Analysis",
    ],
    keywords="polymarket, prediction markets, crypto, betting, CLI",
)
