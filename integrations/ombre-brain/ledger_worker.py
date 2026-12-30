"""On-demand local ledger worker. Importing the client uses only the standard library."""
import argparse
import asyncio
import hmac
import http.client
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import secrets
import stat
import subprocess
import sys
import time


MAX_BYTES = 32 * 1024 * 1024


def _project_key(path):
    return os.path.normcase(str(Path(path).resolve(strict=True)))


def _call(descriptor, project, operation, body, timeout):
    connection_info = json.loads(Path(descriptor).read_text(encoding="utf-8"))
    if project is not None and _project_key(project) != connection_info["project"]:
        raise ValueError("The ledger worker belongs to a different project")
    payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
    if len(payload) > MAX_BYTES:
        raise ValueError("Ledger request too large")
    connection = http.client.HTTPConnection("127.0.0.1", connection_info["port"], timeout=timeout)
    try:
        connection.request("POST", operation, payload, {
            "Authorization": "Bearer " + connection_info["token"],
            "Content-Type": "application/json",
            "X-Ledger-Deadline": str(time.monotonic() + timeout),
        })
        response = connection.getresponse()
        if response.status != 200:
            raise RuntimeError(f"Ledger worker returned HTTP {response.status}")
        data = response.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError("Ledger response too large")
        return json.loads(data)
    finally:
        connection.close()


def client_recall(worker_descriptor, project, records, query, timeout=4.0):
    """No models, proxies or redirects in the caller. Failure never returns old hits."""
    return _call(worker_descriptor, project, "/recall", {"records": records, "query": query}, timeout)


def _private_directory(path):
    """Verify an owner-only run directory, creating it before any secrets are written."""
    if os.name == "nt":
        # DirectorySecurity sets the DACL at creation. Never broaden or rewrite an existing ACL.
        cmd = r"""
$ErrorActionPreference='Stop'
$path=$env:OMBRE_WORKER_PRIVATE_DIR
$sid=[System.Security.Principal.WindowsIdentity]::GetCurrent().User
if (-not [IO.Directory]::Exists($path)) {
    $acl=New-Object System.Security.AccessControl.DirectorySecurity
    $acl.SetOwner($sid)
    $acl.SetAccessRuleProtection($true,$false)
    $rule=New-Object System.Security.AccessControl.FileSystemAccessRule(
        $sid,'FullControl','ContainerInherit,ObjectInherit','None','Allow')
    $acl.AddAccessRule($rule)
    [void][IO.Directory]::CreateDirectory($path,$acl)
}
$acl=[IO.Directory]::GetAccessControl($path)
if ($acl.GetOwner([Security.Principal.SecurityIdentifier]).Value -ne $sid.Value) {exit 1}
foreach($rule in $acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier])) {
    if ($rule.AccessControlType -eq 'Allow' -and
        $rule.IdentityReference.Value -notin @($sid.Value,'S-1-5-18','S-1-5-32-544')) {exit 1}
}
"""
        shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        subprocess.run([str(shell), "-NoProfile", "-NonInteractive", "-Command", cmd],
                       env={**os.environ, "OMBRE_WORKER_PRIVATE_DIR": str(path)}, check=True,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    else:
        path.mkdir(mode=0o700, exist_ok=True)
        info = path.lstat()
        if info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) & 0o077:
            raise PermissionError("Worker descriptor directory must be private to the current user")
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise PermissionError("Expected an unlinked private worker directory")


class Request(BaseHTTPRequestHandler):
    """Authenticated calls from this project, including the existing watcher ping."""

    def log_message(self, *unused):
        pass  # Neither prompts nor tokens belong in a request log.

    def do_POST(self):
        if not hmac.compare_digest(self.headers.get("Authorization", ""), "Bearer " + self.server.token):
            self.send_error(403)
            return
        try:
            length = int(self.headers["Content-Length"])
            if not 0 <= length <= MAX_BYTES or self.headers.get("Transfer-Encoding"):
                raise ValueError("Invalid request size")
            request = json.loads(self.rfile.read(length))
            if self.path == "/stop":
                self.server.running = False
                data = b"true"
            elif self.path == "/recall":
                if set(request) != {"records", "query"}:
                    raise ValueError("Only current records and query are accepted")
                deadline = float(self.headers["X-Ledger-Deadline"])
                remaining = min(3.5, deadline - time.monotonic())
                if remaining <= 0:
                    self.server.expired()
                    raise TimeoutError("Request expired before retrieval")
                result = self.server.run_query(request["records"], request["query"], remaining)
                data = json.dumps(result, ensure_ascii=False).encode("utf-8")
            else:
                self.send_error(404)
                return
        except Exception:
            self.send_error(503, "Ledger recall unavailable")
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class LocalServer(HTTPServer):
    """Keep request handling serial and limit slow readers."""

    def get_request(self):
        connection, address = super().get_request()
        connection.settimeout(5)
        return connection, address

    def handle_error(self, request, client_address):
        pass  # A caller that reached its deadline may already have closed the connection.


class ProjectRecall:
    """Run lookups and one shared refresh on the worker loop, independent of HTTP deadlines."""

    def __init__(self, project, endpoint, args, index, ranker, read_records):
        self.loop = asyncio.get_running_loop()
        self.project, self.endpoint, self.args = project, endpoint, args
        self.index, self.ranker = index, ranker
        self.read_records = read_records
        descriptor = Path(args.descriptor)
        prefix = "" if descriptor.name == "worker.json" else descriptor.name + "."
        self.status = descriptor.with_name(prefix + "recall-status.json")
        self.check = None
        self.checked = 0.0
        self.health = dict(pid=os.getpid(), probe="untested", lookup="untested", timeouts=0)

    def report(self, **fields):
        self.health.update(fields)
        self.health.update(utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                           pending=self.index.pending, fill_error=self.index.fill_error)
        # Never persist a prompt, heading, paragraph, credential or exception message.
        try:
            tmp = self.status.with_suffix(".next")
            tmp.write_text(json.dumps(self.health), encoding="utf-8")
            os.replace(tmp, self.status)
        except OSError:
            pass  # Diagnostics must not take a healthy worker offline.

    def expired(self):
        self.report(lookup="timeout", timeouts=self.health["timeouts"] + 1)

    def ping(self):
        if self.read_records and (not self.check or self.check.done()):
            self.check = asyncio.create_task(self.refresh())

    async def refresh(self):
        from ledger_breath import _digest
        try:
            rows = await asyncio.to_thread(self.read_records, argparse.Namespace(source=[], index=[]),
                                           Path(self.args.project))
            bodies = {_digest(r["text"]): r["text"] for r in rows}
            if not bodies:
                self.report(probe="empty", total=0)
                return
            known = self.index.engine.list_content_hashes()
            missing = sum(known.get(k) != k for k in bodies)
            if missing:
                self.report(probe="warming", total=len(bodies), missing=missing)
            await self.index.ensure(bodies)
            # A real vector lookup, separate from transport and from user-facing hit quality.
            if missing or time.monotonic() - self.checked >= 300 or not self.checked:
                key = min(bodies, key=lambda k: len(bodies[k]))
                result = await self.index.engine.search_similar_strict(
                    bodies[key], top_k=1, allowed_bucket_ids={key})
                if not result or result[0][0] != key or result[0][1] < 0.95:
                    raise RuntimeError("Index self-match failed")
                self.checked = time.monotonic()
                self.health["probe_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            self.report(probe="ok", total=len(bodies), missing=0, probe_error=None)
        except Exception as exc:
            self.checked = 0.0
            self.report(probe="failed", probe_error=type(exc).__name__)

    async def lookup(self, records, query):
        from ledger_breath import recall
        try:
            hits = await recall(self.project, records, query, self.endpoint, self.args.cache_dir,
                                self.ranker, index=self.index)
        except Exception as exc:
            self.report(lookup="failed", lookup_error=type(exc).__name__)
            raise
        self.report(lookup="ok", matches=len(hits), lookup_error=None)
        return hits

    def request(self, records, query, remaining):
        # HTTP runs on a different thread. The watcher's ping always stays a liveness check.
        if not query.strip():
            self.loop.call_soon_threadsafe(self.ping)
            return []
        future = asyncio.run_coroutine_threadsafe(self.lookup(records, query), self.loop)
        try:
            return future.result(timeout=remaining)
        except TimeoutError:
            future.cancel()  # ensure() shields its shared fill.
            self.loop.call_soon_threadsafe(self.expired)
            self.loop.call_soon_threadsafe(self.ping)
            raise

    async def close(self):
        if self.check:
            self.check.cancel()
            await asyncio.gather(self.check, return_exceptions=True)
        await self.index.close()


async def serve(args):
    # Keep heavyweight imports and Chinese tokenizer initialization out of every client call.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import jieba
    from bucket_manager import _filesystem_turn
    from embedding_engine import APIEmbeddingEngine
    from ledger_breath import _configure_local_client, _loopback_url, LedgerIndex, ledger_config
    # A standalone Ombre installation need not have the Skill next to it.
    read_records = None
    if args.ce_scripts:
        scripts = args.ce_scripts
        if not scripts.is_absolute() or not all((scripts / name).is_file()
                                                for name in ("breath.py", "build_navigation.py")):
            raise ValueError("Expected the absolute path to the trusted clear-engineering scripts directory")
        sys.path.insert(0, str(scripts))
        from breath import registered_records as read_records

    project = _project_key(args.project)
    endpoint = json.loads(Path(args.endpoint).read_text(encoding="utf-8-sig"))
    descriptor = Path(args.descriptor).absolute()
    _private_directory(descriptor.parent)
    async with _filesystem_turn(str(descriptor.parent), "worker-" + descriptor.name, timeout_seconds=0.2):
        jieba.initialize()
        dimensions = int(endpoint["dimensions"])
        probe = APIEmbeddingEngine(endpoint.get("api_key") or "local", _loopback_url(endpoint["base_url"]),
                                   endpoint["model"], dimensions, timeout_seconds=4)
        _configure_local_client(probe._client)
        try:
            vector = await asyncio.wait_for(probe.generate_async("warm up"), timeout=4)
            if len(vector) != dimensions:
                raise RuntimeError("Local embedding model did not return its declared dimension")
        finally:
            await probe._client.close()
        reranker = None
        if args.reranker_dir:
            from scope_reranker import ScopeReranker
            reranker = ScopeReranker(args.reranker_dir)
        with LocalServer(("127.0.0.1", 0), Request) as server:
            server.token = secrets.token_hex(32)
            server.running = True
            config = ledger_config(project, endpoint, args.cache_dir)
            # Long paragraphs can take more than 5s on CPU. The shared fill has 90s,
            # while each interactive request still stops waiting after 3.5s.
            config["embedding"]["timeout_seconds"] = 30
            async with _filesystem_turn(config["buckets_dir"], "ledger-recall"):
                index = LedgerIndex(config)
            service = ProjectRecall(project, endpoint, args, index, reranker, read_records)
            server.run_query = service.request
            server.expired = lambda: service.loop.call_soon_threadsafe(service.expired)
            info = {"project": project, "port": server.server_port, "token": server.token}
            temporary = descriptor.with_name("." + descriptor.name + ".new")
            try:
                temporary.write_text(json.dumps(info), encoding="utf-8")
                os.replace(temporary, descriptor)
                service.ping()
                while server.running:
                    # A blocking accept, with no periodic wakeups while idle.
                    await asyncio.to_thread(server.handle_request)
            finally:
                await service.close()
                temporary.unlink(missing_ok=True)
                descriptor.unlink(missing_ok=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    commands = cli.add_subparsers(dest="operation", required=True)
    start = commands.add_parser("serve")
    for option in ("project", "endpoint", "cache-dir", "descriptor"):
        start.add_argument("--" + option, required=True)
    start.add_argument("--ce-scripts", type=Path,
                       help="Trusted absolute Skill scripts directory for startup prefill and index checks")
    start.add_argument("--reranker-dir", help="Trusted local ONNX model_int8.onnx and tokenizer.json")
    commands.add_parser("stop").add_argument("--descriptor", required=True)
    args = cli.parse_args()
    if args.operation == "serve":
        asyncio.run(serve(args))
    else:
        _call(args.descriptor, None, "/stop", {}, 10)
