"""Find zero-star repositories with recent and historical commits."""

import argparse
import json
import sys
from datetime import date, timedelta
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def github(path, **params):
    url = 'https://api.github.com/' + path + '?' + urlencode(params)
    request = Request(url, headers={'User-Agent': 'OpenSource-Rescue'})
    with urlopen(request, timeout=12) as response:
        return json.load(response)


def candidates(language):
    today = date.today()
    old = today - timedelta(days=1095)
    recent = today - timedelta(days=180)
    query = (f'stars:0 fork:false archived:false created:<{old} '
             f'pushed:>={recent} good-first-issues:>0')
    if language:
        query += f' language:"{language}"'
    repos = github('search/repositories', q=query, per_page=12)['items']
    for repo in repos:
        license_id = (repo.get('license') or {}).get('spdx_id')
        if not license_id or license_id == 'NOASSERTION' or repo['stargazers_count']:
            continue
        name = repo['full_name']
        root = f'repos/{name}/'
        try:
            issues = github(root + 'issues', state='open', labels='good first issue',
                            sort='created', direction='asc', per_page=100)
            issue = next((i for i in issues if 'pull_request' not in i
                          and not i['assignees'] and not i['locked']), None)
            if not issue:
                continue
            latest = github(root + 'commits', since=f'{recent}T00:00:00Z', per_page=1)
            if not latest:
                continue
            past = github(root + 'commits', until=f'{old}T00:00:00Z', per_page=1)
            if not past:
                continue
        except HTTPError as error:
            if error.code not in (404, 409):
                raise
            print(f'Skipping unavailable repository: {name}', file=sys.stderr)
            continue
        first = past[0]['commit']['committer']['date'][:10]
        last = latest[0]['commit']['committer']['date'][:10]
        title = ''.join(c for c in issue['title'] if c.isprintable())
        yield (f'{name}  ·  {license_id}  ·  {first} → {last}\n'
               f"  #{issue['number']} {title}\n  {issue['html_url']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('language', nargs='?', help='e.g. Python or Rust')
    args = parser.parse_args()
    found = False
    try:
        for result in candidates(args.language):
            try:
                print(result, flush=True)
            except UnicodeEncodeError:
                # Redirected output on Windows may not support the arrow or issue title.
                encoding = sys.stdout.encoding
                print(result.encode(encoding, 'backslashreplace').decode(encoding), flush=True)
            found = True
    except HTTPError as error:
        if error.code in (403, 429):
            sys.exit('GitHub access restricted or rate limit reached. Try again later.')
        sys.exit(f'GitHub returned HTTP {error.code}: {error.reason}')
    except (URLError, TimeoutError, json.JSONDecodeError) as error:
        sys.exit(f'Could not read GitHub results: {error}')
    if not found:
        print('No matches in this sample. Try another language or omit the filter.')


if __name__ == '__main__':
    main()
