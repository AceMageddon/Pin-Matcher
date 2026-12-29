import os
import shutil
import subprocess
import sys

root = os.path.dirname(os.path.abspath(__file__))
python = root + '/.venv/Scripts/python.exe'
driver = 0
kind = 'cpu'

if sys.version_info < (3, 10):
    print("I'm sorry, Pin Matcher needs Python 3.10 or newer, please update it and try again.")
    sys.exit(1)

if shutil.which('nvidia-smi') != None:
    text = subprocess.run(['nvidia-smi', '--query-gpu=driver_version', '--format=csv,noheader'], capture_output=True, text=True).stdout
    if text.split('.')[0].isdigit():
        driver = int(text.split('.')[0])

if driver > 0:
    kind = 'cu126'
if driver >= 580:
    kind = 'cu130'

if kind == 'cpu':
    print('There is no NVIDIA graphics card, so the model will work on the processor, slowly.')
else:
    print('The model will work on your graphics card.')
print('')

steps = [
    [sys.executable, '-m', 'venv', root + '/.venv'],
    [python, '-m', 'pip', 'install', '--upgrade', 'pip'],
    [python, '-m', 'pip', 'install', 'torch', 'torchvision', '--index-url', 'https://download.pytorch.org/whl/' + kind],
    [python, '-m', 'pip', 'install', '-r', root + '/requirements.txt']
]
for step in steps:
    if subprocess.run(step).returncode != 0:
        print('')
        print("I'm sorry, the installation has failed, the reason is above. Please try again.")
        sys.exit(1)

print('')
print('Pin Matcher is ready, start it with pinmatch.cmd')
