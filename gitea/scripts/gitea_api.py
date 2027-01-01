"""Small Gitea issue client: stdlib only, Python 3.9+, UTF-8 throughout.

Target: --url and --repo, else GITEA_URL and GITEA_REPO, else the HTTP(S) origin remote
of the current Git checkout. Credentials: a token from GITEA_TOKEN (or the variable named
by --token-env), else `git credential fill` for the web origin with prompting disabled.
Secrets are never printed.

Commands print compact JSON. Writes are read back and checked; a mismatch exits with 2.
Every HTTP request and every `git` helper call has a timeout: 30 s by default, set with
--timeout SECONDS (before or after the command) or GITEA_TIMEOUT; no external `timeout`
wrapper is needed. A timeout exits with 1 and one `error:` line naming the operation, URL
and limit.
A timeout during a write means the result is unknown: inspect before repeating it.

  repo                                     repository identity, has_issues, permissions
  labels                                   label names and ids
  get N [--comments]                       issue with body (and comments)
  list [--state open|closed|all] [--labels A,B]
  create --title T --body-file F [--label NAME ...]
  patch N [--title T] [--body-file F] [--state open|closed]
  comment N --body-file F
  append N --body-file F [--state open|closed]
                                           add the file's text to the end of the body after one
                                           blank line (e.g. a ## Result section), optionally
                                           changing the state in the same call
  add-label N NAME
  close N
  replace-text N OLD NEW                   replace every OLD in the body, e.g. branch links

--body-file - reads stdin.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import socket
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

TIMEOUT = 30
PAGE_LIMIT = 50


class ApiError(Exception):
    pass


class VerifyError(Exception):
    pass


def git_output(args: list[str], stdin: str | None = None, env: dict[str, str] | None = None) -> str:
    try:
        result = subprocess.run(
            ["git", *args], input=stdin, capture_output=True, text=True, encoding="utf-8", env=env,
            timeout=TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        print(f"note: `git {args[0]}` timed out after {TIMEOUT:g} s, ignored", file=sys.stderr)
        return ""
    return result.stdout if result.returncode == 0 else ""


def origin_target() -> tuple[str, str]:
    """Web base and owner/repo from an HTTP(S) origin remote, or empty strings."""
    url = git_output(["remote", "get-url", "origin"]).strip()
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https"):
        return "", ""
    segments = parts.path.strip("/").split("/")
    if len(segments) < 2:
        return "", ""
    repo = "/".join(segments[-2:])
    repo = repo[:-4] if repo.endswith(".git") else repo
    prefix = "/".join(segments[:-2])
    base = f"{parts.scheme}://{parts.hostname}" + (f":{parts.port}" if parts.port else "")
    return base + (f"/{prefix}" if prefix else ""), repo


def credential_header(web_base: str, repo: str, token_env: str) -> dict[str, str]:
    token = os.environ.get(token_env)
    if token:
        return {"Authorization": f"token {token}"}
    parts = urllib.parse.urlsplit(web_base)
    host = parts.hostname + (f":{parts.port}" if parts.port else "")
    path = "/".join(p for p in (parts.path.strip("/"), f"{repo}.git") if p)
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never")
    query = f"protocol={parts.scheme}\nhost={host}\npath={path}\n\n"
    fields = dict(
        line.split("=", 1) for line in git_output(["credential", "fill"], query, env).splitlines() if "=" in line
    )
    if fields.get("username") and fields.get("password"):
        pair = f"{fields['username']}:{fields['password']}".encode("utf-8")
        return {"Authorization": "Basic " + base64.b64encode(pair).decode("ascii")}
    return {}


class Gitea:
    def __init__(self, web_base: str, repo: str, headers: dict[str, str]) -> None:
        owner, name = repo.split("/", 1)
        quoted = f"{urllib.parse.quote(owner, safe='')}/{urllib.parse.quote(name, safe='')}"
        self.repo_api = f"{web_base.rstrip('/')}/api/v1/repos/{quoted}"
        self.headers = headers

    def call(self, method: str, path: str, payload: dict | None = None, query: dict | None = None):
        url = self.repo_api + path
        if query:
            url += "?" + urllib.parse.urlencode(query)
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
        request = urllib.request.Request(url, data=data, method=method)
        request.add_header("Accept", "application/json")
        if data is not None:
            request.add_header("Content-Type", "application/json; charset=utf-8")
        for key, value in self.headers.items():
            request.add_header(key, value)
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
                body = response.read().decode("utf-8")
        except urllib.error.HTTPError as error:
            detail = " ".join(error.read().decode("utf-8", "replace").split())[:300]
            raise ApiError(f"{method} {path or '/'}: HTTP {error.code} {detail}") from None
        except OSError as error:  # URLError and socket.timeout (not TimeoutError before 3.10)
            reason = getattr(error, "reason", error)
            state = "result unknown, inspect before repeating" if method != "GET" else "failed"
            if isinstance(reason, (TimeoutError, socket.timeout)):
                raise ApiError(f"{method} {url}: timed out after {TIMEOUT:g} s ({state})") from None
            raise ApiError(f"{method} {path or '/'}: {state}: {error}") from None
        return json.loads(body) if body.strip() else None

    def pages(self, path: str, query: dict | None = None) -> list:
        items: list = []
        page = 1
        while True:
            batch = self.call("GET", path, query={**(query or {}), "page": page, "limit": PAGE_LIMIT})
            if not batch:
                return items
            items.extend(batch)
            page += 1

    def label_ids(self, names: list[str]) -> list[int]:
        labels = self.pages("/labels")
        ids = []
        for name in names:
            matches = [label["id"] for label in labels if label["name"] == name]
            if len(matches) != 1:
                raise ApiError(f"label {name!r}: {len(matches)} matches in repository labels")
            ids.append(matches[0])
        return ids

    def issue(self, number: int) -> dict:
        return self.call("GET", f"/issues/{number}")


def same_text(a: str | None, b: str | None) -> bool:
    return (a or "").replace("\r\n", "\n").strip() == (b or "").replace("\r\n", "\n").strip()


def read_body(path: str) -> str:
    raw = sys.stdin.buffer.read() if path == "-" else open(path, "rb").read()
    return raw.decode("utf-8-sig").replace("\r\n", "\n")


def summary(issue: dict, body: bool = False) -> dict:
    result = {
        "number": issue["number"],
        "title": issue["title"],
        "state": issue["state"],
        "labels": [label["name"] for label in issue.get("labels") or []],
        "html_url": issue["html_url"],
    }
    if body:
        result["body"] = issue.get("body") or ""
    return result


def verify(issue: dict, title: str | None = None, body: str | None = None,
           state: str | None = None, labels: list[str] | None = None) -> None:
    problems = []
    if title is not None and issue["title"] != title:
        problems.append("title")
    if body is not None and not same_text(issue.get("body"), body):
        problems.append("body")
    if state is not None and issue["state"] != state:
        problems.append("state")
    present = {label["name"] for label in issue.get("labels") or []}
    if labels and not set(labels) <= present:
        problems.append("labels")
    if problems:
        raise VerifyError(f"issue #{issue['number']} read-back differs in: {', '.join(problems)}")


def run(api: Gitea, args: argparse.Namespace):
    if args.command == "repo":
        repo = api.call("GET", "")
        keys = ("full_name", "html_url", "default_branch", "private", "has_issues", "permissions")
        return {key: repo.get(key) for key in keys}
    if args.command == "labels":
        return [{"id": label["id"], "name": label["name"]} for label in api.pages("/labels")]
    if args.command == "get":
        result = summary(api.issue(args.number), body=True)
        if args.comments:
            result["comments"] = [
                {"id": c["id"], "user": c["user"]["login"], "created_at": c["created_at"], "body": c["body"]}
                for c in api.pages(f"/issues/{args.number}/comments")
            ]
        return result
    if args.command == "list":
        query = {"state": args.state, "type": "issues"}
        if args.labels:
            query["labels"] = args.labels
        return [summary(issue) for issue in api.pages("/issues", query)]
    if args.command == "create":
        body = read_body(args.body_file)
        payload = {"title": args.title, "body": body, "labels": api.label_ids(args.label)}
        created = api.call("POST", "/issues", payload)
        issue = api.issue(created["number"])
        verify(issue, title=args.title, body=body, labels=args.label)
        return summary(issue)
    if args.command in ("patch", "close"):
        payload: dict = {}
        if args.command == "close":
            payload["state"] = "closed"
        else:
            if args.title is not None:
                payload["title"] = args.title
            if args.body_file is not None:
                payload["body"] = read_body(args.body_file)
            if args.state is not None:
                payload["state"] = args.state
            if not payload:
                raise ApiError("patch: nothing to change")
        api.call("PATCH", f"/issues/{args.number}", payload)
        issue = api.issue(args.number)
        verify(issue, title=payload.get("title"), body=payload.get("body"), state=payload.get("state"))
        return summary(issue)
    if args.command == "comment":
        body = read_body(args.body_file)
        created = api.call("POST", f"/issues/{args.number}/comments", {"body": body})
        comment = api.call("GET", f"/issues/comments/{created['id']}")
        if not same_text(comment.get("body"), body):
            raise VerifyError(f"comment {created['id']} read-back differs")
        return {"issue": args.number, "comment_id": comment["id"], "html_url": comment.get("html_url")}
    if args.command == "append":
        addition = read_body(args.body_file).strip("\n")
        if not addition.strip():
            raise ApiError("append: the file is empty, nothing changed")
        current = (api.issue(args.number).get("body") or "").replace("\r\n", "\n").rstrip()
        new_body = (current + "\n\n" if current else "") + addition + "\n"
        payload = {"body": new_body}
        if args.state is not None:
            payload["state"] = args.state
        api.call("PATCH", f"/issues/{args.number}", payload)
        issue = api.issue(args.number)
        if not (issue.get("body") or "").replace("\r\n", "\n").rstrip().endswith(addition.rstrip()):
            raise VerifyError(f"issue #{args.number} read-back body does not end with the appended text")
        verify(issue, state=args.state)
        return summary(issue)
    if args.command == "add-label":
        api.call("POST", f"/issues/{args.number}/labels", {"labels": api.label_ids([args.name])})
        issue = api.issue(args.number)
        verify(issue, labels=[args.name])
        return summary(issue)
    if args.command == "replace-text":
        body = api.issue(args.number).get("body") or ""
        count = body.count(args.old)
        if count == 0:
            raise ApiError(f"issue #{args.number}: text not found, nothing changed")
        new_body = body.replace(args.old, args.new)
        api.call("PATCH", f"/issues/{args.number}", {"body": new_body})
        issue = api.issue(args.number)
        verify(issue, body=new_body)
        return {**summary(issue), "replaced": count}
    raise ApiError(f"unknown command {args.command}")


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    root.add_argument("--url", default=os.environ.get("GITEA_URL"), help="web base, e.g. http://host:3000")
    root.add_argument("--repo", default=os.environ.get("GITEA_REPO"), help="owner/repo")
    timeout = {"type": float, "metavar": "SECONDS", "help": "per-request timeout, default GITEA_TIMEOUT or 30"}
    root.add_argument("--timeout", default=None, **timeout)
    root.add_argument("--token-env", default="GITEA_TOKEN", help="variable holding an access token")
    sub = root.add_subparsers(dest="command", required=True)
    sub.add_parser("repo")
    sub.add_parser("labels")
    get = sub.add_parser("get")
    get.add_argument("number", type=int)
    get.add_argument("--comments", action="store_true")
    listing = sub.add_parser("list")
    listing.add_argument("--state", choices=("open", "closed", "all"), default="open")
    listing.add_argument("--labels", help="comma-separated label names")
    create = sub.add_parser("create")
    create.add_argument("--title", required=True)
    create.add_argument("--body-file", required=True)
    create.add_argument("--label", action="append", default=[])
    patch = sub.add_parser("patch")
    patch.add_argument("number", type=int)
    patch.add_argument("--title")
    patch.add_argument("--body-file")
    patch.add_argument("--state", choices=("open", "closed"))
    comment = sub.add_parser("comment")
    comment.add_argument("number", type=int)
    comment.add_argument("--body-file", required=True)
    append = sub.add_parser("append")
    append.add_argument("number", type=int)
    append.add_argument("--body-file", required=True)
    append.add_argument("--state", choices=("open", "closed"))
    add_label = sub.add_parser("add-label")
    add_label.add_argument("number", type=int)
    add_label.add_argument("name")
    close = sub.add_parser("close")
    close.add_argument("number", type=int)
    replace = sub.add_parser("replace-text")
    replace.add_argument("number", type=int)
    replace.add_argument("old")
    replace.add_argument("new")
    for command in sub.choices.values():
        # SUPPRESS: an absent option must not overwrite the value given before the command.
        command.add_argument("--timeout", default=argparse.SUPPRESS, **timeout)
    return root


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    args = parser().parse_args()
    global TIMEOUT
    try:
        TIMEOUT = args.timeout if args.timeout is not None else float(os.environ.get("GITEA_TIMEOUT", TIMEOUT))
    except ValueError:
        print("error: GITEA_TIMEOUT must be a number of seconds", file=sys.stderr)
        return 1
    if TIMEOUT <= 0:
        print("error: the timeout must be positive", file=sys.stderr)
        return 1
    web_base, repo = args.url, args.repo
    if not web_base or not repo:
        origin_base, origin_repo = origin_target()
        web_base, repo = web_base or origin_base, repo or origin_repo
    if not web_base or not repo or "/" not in repo:
        print("error: set --url/--repo or GITEA_URL/GITEA_REPO, or run inside an HTTP(S) clone", file=sys.stderr)
        return 1
    headers = credential_header(web_base, repo, args.token_env)
    if not headers:
        print("note: no token or saved Git credential found, using anonymous access", file=sys.stderr)
    api = Gitea(web_base, repo, headers)
    try:
        result = run(api, args)
    except ApiError as error:
        print(f"error: {error}\ntarget: {web_base} {repo}", file=sys.stderr)
        return 1
    except VerifyError as error:
        print(f"verify: {error}", file=sys.stderr)
        return 2
    for item in result if isinstance(result, list) else [result]:
        print(json.dumps(item, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
