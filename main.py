import keywords
import os
import pinterest
import random
import report
import sys
import time
from data import Data

os.environ['HF_HUB_DISABLE_TELEMETRY'] = '1'
os.environ['HF_HUB_DISABLE_SYMLINKS_WARNING'] = '1'
os.environ['TOKENIZERS_PARALLELISM'] = 'false'
sys.stdin.reconfigure(encoding='utf-8', errors='replace')
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.stderr.reconfigure(encoding='utf-8', errors='replace')


def showhelp():
    print('board <link>        the Pinterest board to scan, a folder with pictures works too')
    print('query <file>        take the keywords from a file')
    print('keywords <a, b *2>  add keywords, or change the ones from the file')
    print('like <picture>      pins that look like this picture go higher')
    print('clear               forget all the keywords and pictures')
    print('')
    print('limit <number>      scan no more pins than this, 0 scans them all')
    print('shuffle             scan the pins in random order, no-shuffle returns the order of the board')
    print('seed <number>       repeat a random order from before')
    print('no-download         work without the internet, with the pins you already have, download turns it back on')
    print('cookies <file>      read the board with your login from a cookies.txt')
    print('browser <name>      read the board with your login from a browser, firefox works best')
    print('')
    print('match               scan the board and put the pins in order')
    print('results <number>    how many of the best pins you want to get, 0 gives them all')
    print('export <folder>     copy the best pins into a folder, full-size takes the original pictures')
    print('name <name>         the name for the page and the table')
    print('')
    print('model <name>        best, fast, a name from Hugging Face or a folder with a model')
    print('no-detail           look only at the whole pins, faster but blind to small things, detail turns it back on')
    print('no-open             do not open the page after the match')
    print('data-dir <folder>   keep the pins and pages in another folder')
    print('stop                leave')
    print('')


def match():
    keywords.readkeywords()
    ready = 1
    if Data.board == '':
        ready = 0
        print("I'm sorry, there is no board to scan yet. Type board and its link.")
    if len(Data.klabel) == 0 and len(Data.about) == 0 and len(Data.like) == 0:
        ready = 0
        print("I'm sorry, there is nothing to look for yet. Type keywords and what you want to see.")
    if ready == 1:
        start = time.time()
        keywords.showkeywords()
        pinterest.askboard()
        import rating
        import vision
        vision.loadmodel()
        pinterest.readboard()
        pinterest.pickpins()
        pinterest.downloadpins()
        pinterest.readpins()
        if len(Data.pfile) > 0:
            vision.lookatpins()
        if len(Data.pfile) > 0:
            vision.findcopies()
            rating.ratepins()
            report.writereport()
            report.writetable()
            report.showbest()
            if Data.export == 1:
                report.exportpins()
            print('It took ' + str(round(time.time() - start, 1)) + ' seconds.')
            if Data.page == 1:
                os.startfile(report.reportfile() + '.html')
        else:
            print("I'm sorry, there are no pictures to scan.")
    print('')


for word in sys.argv[1:]:
    if '://' in word and ('pinterest.' in word or 'pin.it/' in word):
        Data.lines.append('board ' + word)
    elif word[:1] == '-' and ' ' not in word and Data.lines[-1:] != ['k'] and Data.lines[-1:] != ['keywords']:
        Data.lines.append(word.strip('-').replace('=', ' ', 1))
    elif len(Data.lines) == 0:
        Data.lines.append('board ' + word)
    else:
        Data.lines[-1] = Data.lines[-1] + ' ' + word

if len(Data.lines) > 0:
    for line in Data.lines.copy():
        if line[:5] == 'seed ':
            Data.lines.remove(line)
            Data.lines.append(line)
    Data.lines.append('match')
    if 'stop' in Data.lines:
        Data.lines.remove('stop')
        Data.lines.append('stop')
    if 'help' in Data.lines or 'h' in Data.lines:
        Data.lines = ['help', 'stop']
else:
    print('Pin Matcher puts your pins in order, the closest to your idea first.')
    print('Give it a board, then the keywords, then type match. Type help to see all the commands.')
    print('')

while Data.command != 'stop':
    if len(Data.lines) > 0:
        text = Data.lines.pop(0)
    else:
        print('Input the command:')
        try:
            text = input()
        except (KeyboardInterrupt, EOFError):
            text = 'stop'
    text = text.strip()
    Data.command = text.split(' ')[0]
    Data.value = text[len(Data.command):].strip().strip('"')
    if 'pinterest.' in Data.command or 'pin.it/' in Data.command:
        Data.value = Data.command
        Data.command = 'board'
    Data.command = Data.command.lower()

    if Data.command == 'q':
        Data.command = 'query'
    if Data.command == 'k':
        Data.command = 'keywords'
    if Data.command == 'n' or Data.command == 'max-results':
        Data.command = 'results'
    if Data.command == 'export-to':
        Data.command = 'export'
    if Data.command == 'cookies-from-browser':
        Data.command = 'browser'
    if Data.command == 'exit' or Data.command == 'quit':
        Data.command = 'stop'

    if Data.command == 'help':
        showhelp()

    if Data.command == 'board':
        pinterest.chooseboard()

    if Data.command == 'query':
        for file in [Data.root + '/' + Data.value, Data.root + '/queries/' + Data.value + '.txt']:
            if os.path.isfile(Data.value) == False and os.path.isfile(file):
                Data.value = file
        if os.path.isfile(Data.value):
            Data.query = os.path.abspath(Data.value)
            print('The keywords will be taken from ' + Data.query)
        else:
            Data.lines = []
            print("I'm sorry, there is no file '" + Data.value + "', please try again.")
        print('')

    if Data.command == 'keywords':
        Data.typed.append(Data.value)
        keywords.readkeywords()
        keywords.showkeywords()
        print('')

    if Data.command == 'like':
        if os.path.isfile(Data.value):
            Data.like.append(os.path.abspath(Data.value))
            print('Pins that look like ' + Data.value + ' will go higher.')
        else:
            Data.lines = []
            print("I'm sorry, there is no picture '" + Data.value + "', please try again.")
        print('')

    if Data.command == 'clear':
        Data.query = ''
        Data.typed = []
        Data.like = []
        print('All the keywords and pictures are forgotten.')
        print('')

    if Data.command == 'limit':
        if Data.value.isdigit():
            Data.limit = int(Data.value)
            if Data.limit > 0:
                print('No more than ' + Data.value + ' pins will be scanned.')
            else:
                print('All the pins will be scanned.')
        else:
            Data.lines = []
            print("I'm sorry, '" + Data.value + "' is not a number, please try again.")
        print('')

    if Data.command == 'shuffle':
        Data.shuffle = 1
        Data.seed = random.randrange(100000)
        print('The pins will be scanned in random order.')
        print('')

    if Data.command == 'no-shuffle':
        Data.shuffle = 0
        print('The pins will be scanned in the order of the board.')
        print('')

    if Data.command == 'seed':
        if Data.value.isdigit():
            Data.shuffle = 1
            Data.seed = int(Data.value)
            print('The pins will be scanned in the random order of seed ' + Data.value + '.')
        else:
            Data.lines = []
            print("I'm sorry, '" + Data.value + "' is not a number, please try again.")
        print('')

    if Data.command == 'results':
        if Data.value.isdigit():
            Data.results = int(Data.value)
            if Data.results > 0:
                print('You will get the best ' + Data.value + ' pins.')
            else:
                print('You will get all the pins.')
        else:
            Data.lines = []
            print("I'm sorry, '" + Data.value + "' is not a number, please try again.")
        print('')

    if Data.command == 'no-download':
        Data.download = 0
        print('Pinterest will be left alone, only the pins you already have will be used.')
        print('')

    if Data.command == 'download':
        Data.download = 1
        Data.listedfrom = ''
        print('The board will be read from Pinterest again.')
        print('')

    if Data.command == 'cookies':
        if os.path.isfile(Data.value):
            Data.cookies = os.path.abspath(Data.value)
            Data.listedfrom = ''
            print('The board will be read with the login from ' + Data.value)
        else:
            Data.lines = []
            print("I'm sorry, there is no file '" + Data.value + "', please try again.")
        print('')

    if Data.command == 'browser':
        Data.browser = Data.value
        Data.listedfrom = ''
        print('The board will be read with your login from ' + Data.value + '.')
        print('')

    if Data.command == 'match':
        try:
            match()
        except KeyboardInterrupt:
            if Data.listing != None:
                Data.listing = None
                Data.listedfrom = ''
                Data.pins = {}
            print('')
            print('The scan is stopped, the pins analysed so far are saved.')
            print('')
        except Exception as error:
            print('')
            print("I'm sorry, the scan has failed. " + type(error).__name__ + ': ' + str(error))
            print('')

    if Data.command == 'export':
        Data.export = 1
        Data.exportfolder = Data.value
        if len(Data.porder) > 0:
            report.exportpins()
        else:
            print('The best pins will be copied after the match.')
        print('')

    if Data.command == 'full-size':
        Data.fullsize = 1
        print('The pins will be exported in their original size.')
        print('')

    if Data.command == 'name':
        Data.name = Data.value
        print('The page and the table will be called ' + Data.value + '.')
        print('')

    if Data.command == 'model':
        Data.modelname = Data.value
        if Data.value == 'best':
            Data.modelname = 'google/siglip2-so400m-patch14-384'
        if Data.value == 'fast':
            Data.modelname = 'google/siglip2-base-patch16-384'
        print('The model will be ' + Data.modelname + '.')
        print('')

    if Data.command == 'detail':
        Data.detail = 1
        print('Every pin will be looked at closer.')
        print('')

    if Data.command == 'no-detail':
        Data.detail = 0
        print('Only the whole pins will be looked at.')
        print('')

    if Data.command == 'no-open':
        Data.page = 0
        print('The page will not be opened.')
        print('')

    if Data.command == 'data-dir':
        Data.home = os.path.abspath(Data.value)
        print('The pins and pages will be kept in ' + Data.home)
        print('')

    if Data.command not in ['', 'help', 'board', 'query', 'keywords', 'like', 'clear', 'limit', 'shuffle', 'no-shuffle',
                            'seed', 'results', 'no-download', 'download', 'cookies', 'browser', 'match', 'export',
                            'full-size', 'name', 'model', 'detail', 'no-detail', 'no-open', 'data-dir', 'stop']:
        Data.lines = []
        print("I'm sorry, there is no command '" + Data.command + "'. Type help to see them all.")
        print('')
