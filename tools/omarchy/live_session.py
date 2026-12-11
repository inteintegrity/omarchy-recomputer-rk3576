"""Pinned SSH work session. Read the password once from stdin; never save it.

Subsequent stdin lines are JSON requests: run, upload, download, stream, or close.
Use only after the board's SSH fingerprint has been verified by its owner.
"""
import argparse
import getpass
import hashlib
import json
from pathlib import Path
import re
import shlex
import sys
import threading
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rk3576_image_remote import Remote


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--fingerprint', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    output = Path(args.output).resolve()
    password = getpass.getpass('SSH password (not saved): ')
    remote = Remote(password, output, args.fingerprint)
    print('PINNED_SSH_READY', flush=True)
    try:
        for line in sys.stdin:
            request = json.loads(line)
            action = request['action']
            try:
                if action == 'close':
                    break
                if action == 'run':
                    script = (Path(request['file']).read_text('utf-8')
                              if 'file' in request else request['script'])
                    remote.run(script, request['label'], accept=tuple(request.get('accept', [0])))
                elif action == 'upload':
                    remote.upload(request['source'], request['destination'])
                elif action == 'download':
                    target = output / request['destination']
                    if not target.resolve().is_relative_to(output):
                        raise ValueError('Download must stay in task output')
                    target.parent.mkdir(parents=True, exist_ok=True)
                    remote.sftp.get(request['source'], str(target))
                    print(json.dumps({'download': str(target), 'bytes': target.stat().st_size,
                                      'sha256': hashlib.file_digest(target.open('rb'), 'sha256').hexdigest()}), flush=True)
                elif action == 'stream':
                    target = output / request['destination']
                    if not target.resolve().is_relative_to(output):
                        raise ValueError('Stream must stay in task output')
                    target.parent.mkdir(parents=True, exist_ok=True)
                    script = 'set -o pipefail\n' + request['script'] + " | tee >(sha256sum | sed 's/^/WIRE_SHA256 /' >&2)\nrc=$?\nwait\nexit \"$rc\""
                    stdin, stdout, stderr = remote.ssh.exec_command('sudo -S -p \'\' bash -c ' + shlex.quote(script))
                    stdin.write(password + '\n'); stdin.flush(); stdin.channel.shutdown_write()
                    errors = []
                    thread = threading.Thread(target=lambda: errors.append(stderr.read()), daemon=True)
                    thread.start()
                    digest = hashlib.sha256(); size = 0; last = time.monotonic()
                    pending = target.with_name(target.name + '.partial')
                    with pending.open('wb') as sink:
                        while chunk := stdout.read(1024 * 1024):
                            sink.write(chunk); digest.update(chunk); size += len(chunk)
                            if time.monotonic() - last > 20:
                                print(f'STREAM {target.name}: {size / 1024**2:.1f} MiB', flush=True)
                                last = time.monotonic()
                    code = stdout.channel.recv_exit_status(); thread.join()
                    error = b''.join(errors).decode('utf-8', 'replace')
                    (output / (request['label'] + '.stderr.txt')).write_text(error, 'utf-8')
                    hashes = re.findall(r'WIRE_SHA256 ([0-9a-f]{64})', error)
                    if code or not hashes or hashes[-1] != digest.hexdigest():
                        raise RuntimeError(f'Stream failed: code={code}; {error[-1500:]}')
                    pending.replace(target)
                    record = {'file': str(target), 'bytes': size, 'sha256': digest.hexdigest(), 'wire_hash_verified': True}
                    (output / (request['label'] + '.json')).write_text(json.dumps(record, indent=2), 'utf-8')
                    print(json.dumps(record), flush=True)
                else:
                    raise ValueError('Unknown action')
                print('REQUEST_FINISHED ' + request.get('label', action), flush=True)
            except Exception as error:
                print('REQUEST_FAILED ' + type(error).__name__ + ': ' + str(error), flush=True)
    finally:
        remote.close()


if __name__ == '__main__':
    main()
