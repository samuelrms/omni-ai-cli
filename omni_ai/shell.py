import json
import os
import re
import select
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import warnings
from dataclasses import dataclass

from .osutils import WINDOWS, group_kwargs, kill_tree

BUILTINS = {'cd', 'pushd', 'popd', 'dirs', 'export', 'unset', 'source', '.', 'alias', 'unalias', 'echo', 'printf',
            'pwd', 'set', 'type', 'command', 'eval', 'exec', 'umask', 'ulimit', 'test', '[', 'true', 'false',
            'wait', 'jobs', 'kill', 'hash', 'builtin', 'readonly', 'shift', 'trap', 'times', 'getopts'}
KEYWORDS = {'if', 'for', 'while', 'until', 'case', 'select', 'function', 'time', '{', '(', '((', '[['}
STOPWORDS = {
    'a', 'o', 'os', 'as', 'um', 'uma', 'uns', 'umas', 'de', 'do', 'da', 'dos', 'das', 'em', 'no', 'na', 'nos', 'nas',
    'pra', 'para', 'por', 'pelo', 'pela', 'que', 'como', 'qual', 'quais', 'onde', 'quando', 'porque', 'é',
    'e', 'com', 'sem', 'me', 'meu', 'minha', 'isso', 'isto', 'essa', 'esse', 'este', 'esta', 'aqui', 'ele', 'ela',
    'the', 'an', 'of', 'to', 'in', 'on', 'for', 'with', 'what', 'how', 'why', 'where', 'when', 'is', 'are', 'was',
    'this', 'that', 'these', 'those', 'my', 'it', 'its', 'does', 'please', 'should', 'could', 'would', 'can', 'all',
    'el', 'la', 'los', 'las', 'del', 'al', 'cómo', 'qué', 'cuál', 'dónde', 'mi', 'eso', 'esto',
    'le', 'les', 'des', 'du', 'une', 'est', 'pour', 'avec', 'quoi', 'comment', 'pourquoi', 'où', 'ce', 'cette', 'mon',
}
ASSIGNMENT = re.compile(r'[A-Za-z_][A-Za-z0-9_]*=.*')
SHELL_SYNTAX = re.compile(r'[|&;<>$`*=/~\\(){}\[\]]|(^|\s)-|\.\w')
POSIX_SHELLS = {'sh', 'bash', 'zsh', 'dash', 'ksh', 'mksh', 'yash', 'ash'}
IGNORED_ENV = {'_', 'SHLVL', 'PWD', 'OLDPWD', 'OMNI_STATE', 'OMNI_PYTHON'}
TAIL = 64 * 1024
ANSI = re.compile(r'\x1b\][^\x07]*(?:\x07|\x1b\\)|\x1b\[[0-?]*[ -/]*[@-~]|\x1b[()][A-Za-z0-9]|\r')
STATE_TRAP = ('trap \'__omni_rc=$?; "$OMNI_PYTHON" -I -c "import json, os, sys; '
              'json.dump({\\"rc\\": int(sys.argv[1]), \\"cwd\\": os.getcwd(), \\"env\\": dict(os.environ)}, '
              'open(os.environ[\\"OMNI_STATE\\"], \\"w\\"))" "$__omni_rc" 2>/dev/null; exit $__omni_rc\' EXIT\n')


@dataclass
class Block:
    id: int
    command: str
    cwd: str
    rc: int
    seconds: float
    output: str = ''


def parse_aliases(text):
    found = {}
    for line in text.splitlines():
        match = re.match(r"^(?:alias\s+)?([^=\s'\"]+)=(.*)$", line.strip())
        if not match:
            continue
        name, raw = match.groups()
        try:
            parts = shlex.split(raw)
        except ValueError:
            continue
        found[name] = parts[0] if len(parts) == 1 else raw
    return found


def program():
    if WINDOWS:
        return os.environ.get('COMSPEC') or 'cmd.exe'
    chosen = os.environ.get('SHELL') or ''
    if os.path.basename(chosen) in POSIX_SHELLS and os.access(chosen, os.X_OK):
        return chosen
    return shutil.which('bash') or '/bin/sh'


def is_command(word, aliases=(), path=None):
    if word in aliases or word in BUILTINS or word in KEYWORDS:
        return True
    if word.startswith(('./', '../', '/', '~/')):
        return os.path.exists(os.path.expanduser(word))
    return bool(re.fullmatch(r'[\w.+-]+', word)) and shutil.which(word, path=path) is not None


def looks_like_prose(line, first, rest):
    if line.rstrip().endswith('?'):
        return True
    if first[:1].isupper() and rest:
        return True
    if SHELL_SYNTAX.search(' '.join(rest)):
        return False
    lowered = [word.lower().strip(',.:!') for word in rest]
    return any(word in STOPWORDS for word in lowered) or (len(rest) >= 5 and all(w.isalpha() for w in lowered))


def route(line, aliases=(), path=None):
    text = line.strip()
    if text.startswith('!'):
        return 'shell', text[1:].strip()
    if text.startswith('?'):
        return 'ai', text[1:].strip()
    if not text or '\n' in text:
        return 'ai', text
    try:
        words = shlex.split(text)
    except ValueError:
        return 'ai', text
    start = 0
    while start < len(words) and ASSIGNMENT.fullmatch(words[start]):
        start += 1
    if start and start == len(words):
        return 'shell', text
    if not words or not is_command(words[start], aliases, path):
        return 'ai', text
    if looks_like_prose(text, words[start], words[start + 1:]):
        return 'ask', text
    return 'shell', text


def expand_alias(command, aliases):
    seen = set()
    while True:
        first, separator, rest = command.partition(' ')
        if first not in aliases or first in seen:
            return command
        seen.add(first)
        expansion = aliases[first]
        command = expansion + separator + rest
        if expansion.split(' ', 1)[0] == first:
            return command


SECRET_KINDS = ('API_KEY', 'SECRET', 'PRIVATE_KEY', 'CONN_STRING', 'URL_WITH_CREDS')


def redact(text):
    from .pii.masker import PIIMasker
    masker = PIIMasker()
    masker.patterns = [item for item in masker.patterns if item[0] in SECRET_KINDS]
    masked, mapping = masker.mask(text, 'redacted')
    return re.sub(r'\[(?:%s)_redacted_\d+\]' % '|'.join(SECRET_KINDS), '[REDACTED]', masked), len(mapping)


def fenced(text):
    return re.sub(r'(?i)<(/?terminal)>', r'‹\1›', text)


def tail(text, lines=120, chars=6000):
    return '\n'.join(text.rstrip('\n').splitlines()[-lines:])[-chars:]


def git_status(cwd):
    try:
        out = subprocess.run(['git', '-c', 'core.fsmonitor=false', 'status', '--short', '--branch'], cwd=cwd,
                             capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=3,
                             stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return ''
    return tail(out.stdout, 40, 2000) if out.returncode == 0 else ''


def clean_output(data):
    return ANSI.sub('', data.decode('utf-8', 'replace'))


class Shell:

    def __init__(self, cwd, shell=None, environ=None):
        self.cwd = cwd
        self.program = shell or program()
        self.env = dict(os.environ if environ is None else environ)
        self.blocks = []
        self.aliases = {}
        self._loader = None

    def load_aliases(self):
        if WINDOWS or self._loader:
            return
        def load():
            try:
                out = subprocess.run([self.program, '-ic', 'alias'], capture_output=True, text=True, encoding='utf-8',
                                     errors='replace', stdin=subprocess.DEVNULL, timeout=8, cwd=self.cwd, env=self.env,
                                     start_new_session=True)
                self.aliases = parse_aliases(out.stdout)
            except (OSError, subprocess.SubprocessError):
                pass
        self._loader = threading.Thread(target=load, daemon=True)
        self._loader.start()

    def route(self, line):
        return route(line, self.aliases, self.env.get('PATH'))

    def find(self, number=None):
        if number is None:
            return next((block for block in reversed(self.blocks) if block.rc != 0), None)
        return next((block for block in self.blocks if block.id == number), None)

    def run(self, command, attached=True, write=None):
        command = expand_alias(command, self.aliases)
        started, folder = time.time(), self.cwd
        fd, state = tempfile.mkstemp(prefix='omni-shell-')
        os.close(fd)
        env = dict(self.env, OMNI_STATE=state, OMNI_PYTHON=sys.executable)
        try:
            if WINDOWS:
                rc, output = self._windows(command, env, attached, write)
            else:
                argv = [self.program, '-c', STATE_TRAP + command]
                if attached and sys.stdin.isatty():
                    rc, output = pty_run(argv, self.cwd, env)
                else:
                    rc, output = pipe_run(argv, self.cwd, env, write)
                rc = self._absorb(state, rc)
        finally:
            try:
                os.unlink(state)
            except OSError:
                pass
        block = Block(len(self.blocks) + 1, command, folder, rc, time.time() - started, output[-TAIL:])
        self.blocks.append(block)
        del self.blocks[:-50]
        return block

    def _absorb(self, state, rc):
        try:
            with open(state, encoding='utf-8') as stream:
                data = json.load(stream)
        except (OSError, ValueError):
            return rc
        if os.path.isdir(data.get('cwd', '')):
            self.cwd = data['cwd']
        env = {k: v for k, v in data.get('env', {}).items() if k not in IGNORED_ENV}
        if env:
            self.env = env
        return data.get('rc', rc)

    def _windows(self, command, env, attached, write):
        target = re.fullmatch(r'\s*cd(?:\s+/d)?\s+(.+?)\s*', command, re.IGNORECASE)
        if target:
            folder = os.path.abspath(os.path.join(self.cwd, os.path.expandvars(target.group(1).strip('"'))))
            if os.path.isdir(folder):
                self.cwd = folder
                return 0, ''
            return 1, f'{folder}: not a folder\n'
        argv = [self.program, '/d', '/s', '/c', command]
        if attached and sys.stdin.isatty():
            return subprocess.run(argv, cwd=self.cwd, env=env).returncode, ''
        return pipe_run(argv, self.cwd, env, write)


def pipe_run(argv, cwd, env, write=None):
    process = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, **group_kwargs())
    captured = []
    try:
        for raw in iter(process.stdout.readline, b''):
            line = raw.decode('utf-8', 'replace')
            captured.append(line)
            if write:
                write(line.rstrip('\n'))
        return process.wait(), ''.join(captured)
    except KeyboardInterrupt:
        kill_tree(process)
        process.wait()
        return 130, ''.join(captured)
    finally:
        process.stdout.close()


def pty_run(argv, cwd, env, forward=True, out_fd=None):
    import fcntl
    import pty
    import struct
    import termios
    import tty
    out_fd = sys.stdout.fileno() if out_fd is None else out_fd
    size = shutil.get_terminal_size()
    packed = struct.pack('HHHH', size.lines, size.columns, 0, 0)
    sys.stdout.flush()
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', DeprecationWarning)
        pid, master = pty.fork()
    if pid == 0:
        try:
            fcntl.ioctl(0, termios.TIOCSWINSZ, packed)
            os.chdir(cwd)
            os.execvpe(argv[0], argv, env)
        finally:
            os._exit(127)
    stdin = sys.stdin.fileno() if forward else None
    saved = None
    if stdin is not None:
        saved = termios.tcgetattr(stdin)
        tty.setraw(stdin)

    def resize(*_):
        current = shutil.get_terminal_size()
        try:
            fcntl.ioctl(master, termios.TIOCSWINSZ, struct.pack('HHHH', current.lines, current.columns, 0, 0))
        except OSError:
            pass
    previous = signal.signal(signal.SIGWINCH, resize) if threading.current_thread() is threading.main_thread() else None
    captured = bytearray()
    status = None
    try:
        while True:
            ready, _, _ = select.select([master] + ([stdin] if stdin is not None else []), [], [], 0.1)
            if master in ready:
                try:
                    data = os.read(master, 65536)
                except OSError:
                    data = b''
                if not data:
                    break
                os.write(out_fd, data)
                captured += data
                del captured[:-TAIL]
            if stdin is not None and stdin in ready:
                data = os.read(stdin, 4096)
                if data:
                    os.write(master, data)
            if status is None and not ready:
                done, status_code = os.waitpid(pid, os.WNOHANG)
                if done:
                    status = status_code
                    captured += drain(master, out_fd)
                    break
    finally:
        if saved is not None:
            termios.tcsetattr(stdin, termios.TCSAFLUSH, saved)
        if previous is not None:
            signal.signal(signal.SIGWINCH, previous)
        os.close(master)
    if status is None:
        _, status = os.waitpid(pid, 0)
    return os.waitstatus_to_exitcode(status), clean_output(bytes(captured[-TAIL:]))


def drain(master, out_fd):
    left = bytearray()
    while select.select([master], [], [], 0)[0]:
        try:
            data = os.read(master, 65536)
        except OSError:
            break
        if not data:
            break
        os.write(out_fd, data)
        left += data
    return left
