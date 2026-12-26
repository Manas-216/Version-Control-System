# Version Control System project for DBMS course

This is a simple version control system that keeps track of changes made to a codebase. It allows creation of multiple repositories, pull requests, and comitting of changes and raising of issues. Users can create their own repositories or collaborate with others on a shared repo. A MySQL database stores data about users, repositories and commits. The UI is implemented in ...  . A flask API is used by the UI to communicate with the backend.

## Setup
    1.Create a empty folder

    1. clone the repo
    > `git clone`

    2.Create a python virtual environment
    >For windows run the following commands
    >cd into the folder where u cloned the repo
    > run `python -m venv .venv`
    This should create a virtual environment
    Run the activation script
    >.\.venv\Scripts\activate.bat
    This will activate the virtual environment