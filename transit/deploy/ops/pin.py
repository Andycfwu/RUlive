"""Pin a reviewed, running live release while the watchdog is stopped."""
import json
import re
import subprocess
import sys
from pathlib import Path

from watch import SERVICES, ROOT, write


def pin(digest, directory):
    if not re.fullmatch('[a-f0-9]{64}', digest):
        raise ValueError('Expected reviewed schedule SHA-256')
    if subprocess.run(['systemctl', 'is-active', '--quiet', 'rulive-watch']).returncode != 3:
        raise RuntimeError('Stop the installed watchdog before pinning')
    ids = {}
    for name in SERVICES:
        data = subprocess.check_output(['docker', 'inspect', 'rulive-transit-' + name + '-1'])
        container = json.loads(data)[0]
        config = container['Config']
        labels = config['Labels']
        if (labels['com.docker.compose.project.working_dir'] != str(Path(directory).resolve())
                or labels['com.docker.compose.service'] != name
                or container['State']['Health']['Status'] != 'healthy'):
            raise RuntimeError('Unexpected or unhealthy ' + name)
        if name in ('worker', 'api', 'web') and config['Image'] != 'rulive-transit:schedule-' + digest:
            raise RuntimeError('Unexpected image for ' + name)
        if name == 'worker' and ('TRANSIT_ALLOW_COLLECTION=yes' not in config['Env']
                                 or container['HostConfig']['RestartPolicy']['Name'] != 'no'):
            raise RuntimeError('Worker must be opted in with Docker restart disabled')
        ids[name] = container['Id']
    write(ROOT / 'release.json', ids)


if __name__ == '__main__':
    pin(*sys.argv[1:])
