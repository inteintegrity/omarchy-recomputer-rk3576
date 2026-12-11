"""Meaningful first-owner integration check inside the task's ARM container."""
from pathlib import Path
import json,os,pty,secrets,select,subprocess,time

assert os.environ.get('container')=='systemd-nspawn'
assert json.loads(Path('/etc/recomputer-prototype.json').read_text())['profile']=='rk3576-vendor-offline-20261209'
integrated=Path('/etc/recomputer-omarchy.json').exists()
output=Path('/run/integrated-output' if integrated else '/run/prototype-output')
assert subprocess.check_output(['uname','-m']).strip()==b'aarch64'
assert not any(line.split(':')[2]=='1000' for line in Path('/etc/passwd').read_text().splitlines())
password=secrets.token_urlsafe(24)
master,slave=pty.openpty()
proc=subprocess.Popen(['/bin/bash','/usr/local/sbin/recomputer-firstboot'],stdin=slave,stdout=slave,stderr=slave,start_new_session=True)
os.close(slave);buffer=b''
def expect(text,seconds=60):
    global buffer
    target=text.encode();deadline=time.monotonic()+seconds
    while target not in buffer:
        if time.monotonic()>deadline:raise RuntimeError('Owner setup prompt timed out: '+text)
        if select.select([master],[],[],1)[0]:
            try:block=os.read(master,65536)
            except OSError:block=b''
            if not block:raise RuntimeError('Owner setup exited early')
            buffer+=block
    buffer=buffer.split(target,1)[1]
def send(value):os.write(master,value.encode()+b'\n')
def run(*command,input=None):return subprocess.check_output(command,input=input,stderr=subprocess.DEVNULL).decode().strip()
try:
    expect('Username: ');send('root')
    expect('That name already exists.');expect('Username: ');send('ownercheck')
    expect('Password: ');send('short')
    expect('Confirm password: ');send('short')
    expect('Use a password of at least 8 characters.')
    expect('Password: ');send(password)
    expect('Confirm password: ');send(password+'different')
    expect('Passwords do not match.');expect('Password: ');send(password)
    expect('Confirm password: ');send(password)
    expect('Account created.',300 if integrated else 90)
    assert proc.wait(timeout=20)==0
    assert run('id','-u','ownercheck')=='1000'
    assert {'wheel','audio','video','render'}<=set(run('id','-nG','ownercheck').split())
    saved=run('getent','shadow','ownercheck').split(':')[1]
    assert saved.startswith('$6$')
    verified=run('openssl','passwd','-6','-salt',saved.split('$')[2],'-stdin',input=(password+'\n').encode())
    assert verified==saved
    assert Path('/var/lib/recomputer-firstboot/owner-created').read_text().strip()=='ownercheck'
    run('visudo','-c')
    sudo_policy=run('sudo','-l','-U','ownercheck')
    assert 'ALL' in sudo_policy
    if integrated:
        # Upstream allows a finite set of Omarchy helpers, not arbitrary sudo.
        denied=subprocess.run(['runuser','-u','ownercheck','--','sudo','-n','/usr/bin/true'],capture_output=True)
        assert denied.returncode!=0, 'Arbitrary sudo must require the chosen password'
        home=Path('/home/ownercheck')
        assert (home/'.local/state/recomputer/omarchy-user-ready').is_file()
        assert (home/'.local/state/omarchy/current/theme/hyprland.lua').is_file()
        assert (home/'.local/state/omarchy/current/theme/foot.ini').is_file()
        assert 'omarchy_preinstalled_bindings = false' in (home/'.config/hypr/hyprland.lua').read_text()
        assert (home/'.local/state/omarchy/done/finalize-user').exists()
        import tomllib
        login=tomllib.loads(Path('/etc/greetd/config.toml').read_text())
        assert 'initial_session' not in login
        assert login['default_session']['command'].endswith('greeter ownercheck')
        assert login['default_session']['user']=='greeter'
        report_theme=(home/'.local/state/omarchy/current/theme.name').read_text().strip()
        runtime=Path('/run/recomputer-config-check');runtime.mkdir(mode=0o700,exist_ok=True);os.chown(runtime,1000,1000)
        config_check=subprocess.run(['runuser','-u','ownercheck','--','env','HOME='+str(home),'OMARCHY_PATH=/usr/share/omarchy','XDG_RUNTIME_DIR='+str(runtime),'Hyprland','--verify-config','-c',str(home/'.config/hypr/hyprland.lua')],capture_output=True,text=True,timeout=90)
        (output/'logs/hyprland-config-check.txt').write_text(config_check.stdout+config_check.stderr)
        assert config_check.returncode==0,'Hyprland rejected the generated Lua configuration'
    else:assert 'NOPASSWD' not in sudo_policy
    run('ssh-keygen','-q','-t','ed25519','-N','','-f','/run/recomputer-smoke-hostkey')
    run('sshd','-t','-h','/run/recomputer-smoke-hostkey')
    effective=run('sshd','-T','-h','/run/recomputer-smoke-hostkey','-C','user=ownercheck,host=localhost,addr=127.0.0.1')
    (output/'logs').mkdir(exist_ok=True)
    (output/'logs/sshd-effective-config.txt').write_text(effective)
    policy={}
    for line in effective.splitlines():
        key,separator,value=line.partition(' ')
        if separator:policy[key.lower()]=value
    (output/'ssh-effective-policy.json').write_text(json.dumps({key:policy.get(key) for key in ['permitrootlogin','passwordauthentication','allowgroups','allowusers']},indent=2))
    assert policy['permitrootlogin']=='no' and policy['allowgroups'].split()==['wheel'] and policy['passwordauthentication']=='yes'
    report={'aarch64_real_owner_program_executed':True,'system_username_collision_rejected':True,'short_password_rejected':True,'password_mismatch_retried':True,'uid_1000_created':True,'wheel_and_graphics_groups_verified':True,'chosen_password_verified':True,'sudo_policy_verified':True,'sshd_policy_verified':True,'test_password_saved':False,'hardware_tested':False}
    if integrated:report.update(omarchy_official_user_finalizer_executed=True,theme=report_theme,theme_and_terminal_defaults_present=True,hyprland_lua_configuration_validated=True,no_autologin=True,arbitrary_passwordless_sudo_denied=True)
    (output/'owner-flow-test.json').write_text(json.dumps(report,indent=2))
    print('ARM_OWNER_FLOW_INTEGRATION_PASSED',flush=True)
finally:
    if proc.poll() is None:proc.kill();proc.wait()
    os.close(master)
    subprocess.run(['userdel','-r','ownercheck'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    for name in ['owner-created','pending-owner']:
        Path('/var/lib/recomputer-firstboot',name).unlink(missing_ok=True)
