from setuptools import find_packages, setup

setup(
    name="can-auto-test",
    version="1.0.0",
    description="Multi-Agent CAN Signal Automated Testing System",
    author="Your Name",
    python_requires=">=3.10",
    packages=find_packages(exclude=["tests"]),
    install_requires=[
        "cantools>=39.0",
        "pydantic>=2.0",
        "structlog>=24.0",
        "pyyaml>=6.0",
        "jinja2>=3.0",
    ],
    extras_require={
        "dev": [
            "pytest>=8.0",
            "pytest-asyncio>=0.23",
        ],
    },
    entry_points={
        "console_scripts": [
            "can-auto-test=main:main",
        ],
    },
)
