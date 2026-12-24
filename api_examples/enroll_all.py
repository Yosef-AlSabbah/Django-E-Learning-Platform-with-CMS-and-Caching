"""Enrol an account in every available course through the REST API.

    python api_examples/enroll_all.py USERNAME [--base-url http://127.0.0.1:8000/api/]

The password is read from the EDUCA_PASSWORD variable, or asked for.
"""

import argparse
import getpass
import os

import requests


def main():
    parser = argparse.ArgumentParser(description='Enrol an account in every course.')
    parser.add_argument('username')
    parser.add_argument('--base-url', default='http://127.0.0.1:8000/api/')
    args = parser.parse_args()
    password = os.environ.get('EDUCA_PASSWORD') or getpass.getpass()

    url = f'{args.base_url}courses/'
    while url:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        page = response.json()
        for course in page['results']:
            enrolment = requests.post(
                f'{args.base_url}courses/{course["id"]}/enroll/',
                auth=(args.username, password),
                timeout=10,
            )
            enrolment.raise_for_status()
            print(f'Enrolled in {course["title"]}')
        url = page['next']


if __name__ == '__main__':
    main()
