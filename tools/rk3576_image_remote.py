"""SSH transport for the RK3576 image build; never persist plaintext credentials."""
from pathlib import Path
import base64
import hashlib
import re
import shlex
import threading
import time

import paramiko


class Remote:
    def __init__(self, password, output, expected_fingerprint=None):
        self.password = password
        self.output = Path(output)
        self.output.mkdir(parents=True, exist_ok=True)
        self.ssh = paramiko.SSHClient()
        if expected_fingerprint:
            class PinnedKey(paramiko.MissingHostKeyPolicy):
                def missing_host_key(self, client, hostname, key):
                    actual = "SHA256:" + base64.b64encode(hashlib.sha256(key.asbytes()).digest()).decode().rstrip("=")
                    if actual != expected_fingerprint:
                        raise paramiko.SSHException("SSH fingerprint differs from console-verified fingerprint")
                    client.get_host_keys().add(hostname, key.get_name(), key)
            self.ssh.set_missing_host_key_policy(PinnedKey())
        else:
            self.ssh.load_system_host_keys()
            self.ssh.set_missing_host_key_policy(paramiko.RejectPolicy())
        self.ssh.connect("192.168.3.120", username="seeed", password=password,
                         look_for_keys=False, allow_agent=False, timeout=15, auth_timeout=20)
        self.ssh.get_transport().set_keepalive(30)
        self.sftp = self.ssh.open_sftp()

    def run(self, script, label, accept=(0,), callback=None):
        stdin, stdout, stderr = self.ssh.exec_command("sudo -S -p '' bash -c " + shlex.quote(script))
        stdin.write(self.password + "\n")
        stdin.flush()
        stdin.channel.shutdown_write()
        errors = []
        thread = threading.Thread(target=lambda: errors.append(stderr.read()), daemon=True)
        thread.start()
        lines = []
        callback_error = None
        for line in iter(stdout.readline, ""):
            lines.append(line)
            print(line.rstrip(), flush=True)
            if callback:
                try:
                    callback(line.strip())
                except Exception as error:
                    callback_error = error
        rc = stdout.channel.recv_exit_status()
        thread.join()
        error = b"".join(errors).decode("utf-8", "replace")
        (self.output / (label + ".stdout.txt")).write_text("".join(lines), "utf-8")
        (self.output / (label + ".stderr.txt")).write_text(error, "utf-8")
        if callback_error is not None:
            raise callback_error
        if rc not in accept:
            raise RuntimeError(f"{label}: exit {rc}; {error[-2500:]}")
        return "".join(lines)

    def password_hash(self):
        stdin, stdout, stderr = self.ssh.exec_command("openssl passwd -6 -stdin")
        stdin.write(self.password + "\n")
        stdin.flush()
        stdin.channel.shutdown_write()
        value = stdout.read().decode().strip()
        if stdout.channel.recv_exit_status() or not value.startswith("$6$"):
            raise RuntimeError("Unable to derive image login password hash")
        return value

    def upload(self, source, destination):
        previous = [time.monotonic()]
        def progress(done, total):
            if time.monotonic() - previous[0] > 25:
                print(f"Uploading {Path(source).name}: {done/1024**2:.0f}/{total/1024**2:.0f} MiB", flush=True)
                previous[0] = time.monotonic()
        self.sftp.put(str(source), destination, callback=progress)

    def stream_image(self, source, destination):
        destination = Path(destination)
        command = ("set -o pipefail; cat " + shlex.quote(source) +
                   " | tee >(sha256sum | sed 's/^/RAW_SHA256 /' >&2) | gzip -1 "
                   "| tee >(sha256sum | sed 's/^/WIRE_SHA256 /' >&2); rc=$?; wait; exit \"$rc\"")
        stdin, stdout, stderr = self.ssh.exec_command("sudo -S -p '' bash -c " + shlex.quote(command))
        stdin.write(self.password + "\n"); stdin.flush(); stdin.channel.shutdown_write()
        errors = []
        thread = threading.Thread(target=lambda: errors.append(stderr.read()), daemon=True)
        thread.start()
        digest = hashlib.sha256(); size = 0; last = time.monotonic()
        with destination.open("wb") as target:
            while data := stdout.read(1024**2):
                target.write(data); digest.update(data); size += len(data)
                if time.monotonic() - last > 25:
                    print(f"Export {destination.name}: {size/1024**3:.2f} GiB compressed received", flush=True)
                    last = time.monotonic()
        rc = stdout.channel.recv_exit_status(); thread.join()
        text = b"".join(errors).decode("utf-8", "replace")
        (self.output / (destination.name + ".stderr.txt")).write_text(text, "utf-8")
        raw = re.findall(r"RAW_SHA256 ([0-9a-f]{64})", text)
        wire = re.findall(r"WIRE_SHA256 ([0-9a-f]{64})", text)
        if rc or not raw or not wire or wire[-1] != digest.hexdigest():
            raise RuntimeError(f"Partition stream failed: {destination.name}, exit={rc}")
        print(f"Export verified: {destination.name}", flush=True)
        return {"file": destination.name, "compressed_bytes": size,
                "sha256": digest.hexdigest(), "raw_sha256": raw[-1], "transfer_verified": True}

    def close(self):
        self.sftp.close()
        self.ssh.close()
