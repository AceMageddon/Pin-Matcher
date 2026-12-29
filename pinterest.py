import hashlib
import http.client
import json
import os
import random
import re
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from data import Data
from gallery_dl import config, extractor
from tqdm import tqdm


def chooseboard():
    Data.listedfrom = ''
    kind = 0
    if 'pinterest.' in Data.value or 'pin.it/' in Data.value:
        kind = 1
    if os.path.isdir(Data.value):
        kind = 2

    if kind == 0:
        Data.lines = []
        print("I'm sorry, '" + Data.value + "' is neither a Pinterest link nor a folder, please try again.")

    if kind == 1:
        link = Data.value
        if link[:4] != 'http':
            link = 'https://' + link
        link = urllib.parse.urlparse(link)
        name = link.path.strip('/').replace('/', '_')
        Data.board = 'https://' + link.netloc + link.path
        if 'pin.it' in link.netloc:
            name = 'pinit_' + name
        if link.path[:12] == '/search/pins':
            words = urllib.parse.parse_qs(link.query).get('q', [''])[0]
            name = 'search_' + words
            Data.board = Data.board + '?q=' + urllib.parse.quote(words)
        name = re.sub(r'[^\w.-]+', '-', urllib.parse.unquote(name)).strip('-._')
        if name == '':
            name = 'board'
        Data.online = 1
        Data.boardname = name[:80]
        print('The board is chosen: ' + Data.board)

    if kind == 2:
        Data.board = os.path.abspath(Data.value)
        name = re.sub('[^A-Za-z0-9._-]+', '-', os.path.basename(Data.board)).strip('-._')
        if name == '':
            name = 'board'
        number = hashlib.sha1(Data.board.lower().encode('utf-8')).hexdigest()
        Data.online = 0
        Data.boardname = name[:80] + '-' + number[:6]
        print('The pictures will be taken from ' + Data.board)
    print('')


def askboard():
    Data.folder = Data.home + '/' + Data.boardname
    Data.images = Data.board
    if Data.online == 1:
        Data.images = Data.folder + '/images'
    if Data.online == 1 and Data.download == 1:
        amount = 0
        if Data.shuffle == 0:
            amount = Data.limit
        if '/search/pins' in Data.board and amount == 0:
            amount = 200
            print('A search has no end, so only the first 200 pins are taken.')
        if Data.listedfrom != Data.board + ' ' + str(amount):
            config.clear()
            config.set((), 'videos', False)
            if Data.cookies != '':
                config.set((), 'cookies', Data.cookies)
            if Data.browser != '':
                config.set((), 'cookies', Data.browser.split(':', 1))
            Data.listedfrom = Data.board + ' ' + str(amount)
            Data.amount = amount
            Data.seen = 0
            Data.sizes = {}
            Data.problem = ''
            Data.pins = {}
            Data.listing = threading.Thread(target=listboard, args=(Data.pins,), daemon=True)
            Data.listing.start()


def listboard(pins):
    try:
        source = extractor.find(Data.board)
        if source == None:
            Data.problem = 'This link has no pins behind it.'
        else:
            listpins(source, pins)
    except Exception as error:
        Data.problem = str(error)


def listpins(source, pins):
    for message in source:
        if message[0] == 2:
            Data.seen = Data.seen + 1
        if message[0] == 3:
            addpin(pins, message[1], message[2])
        if message[0] == 6:
            listpins(message[2]['_extractor'].from_url(message[1]), pins)
        if pins is not Data.pins:
            break
        if Data.amount > 0 and len(pins) >= Data.amount:
            break


def readboard():
    if Data.online == 1 and Data.download == 1:
        if Data.listing != None:
            bar = tqdm(desc='Reading the board', unit=' pins')
            while Data.listing.is_alive():
                bar.update(len(Data.pins) - bar.n)
                time.sleep(0.2)
            bar.update(len(Data.pins) - bar.n)
            bar.close()
            Data.listing = None
            Data.listed = list(Data.pins)
            size = sum(Data.sizes.values())
            if Data.problem != '':
                Data.listedfrom = ''
            if len(Data.listed) == 0:
                Data.listedfrom = ''
                print("I'm sorry, Pinterest didn't give any pins. " + Data.problem)
                print('Check the link and the internet. If the board is secret, use cookies or browser, the README tells how.')
            elif Data.problem != '':
                print("I'm sorry, Pinterest stopped before the end of the board. " + Data.problem)
            elif Data.board.strip('/').count('/') < 5 and Data.amount == 0 and Data.seen < 0.9 * size and Data.cookies == '' and Data.browser == '':
                print('Pinterest showed only ' + str(Data.seen) + ' of the ' + str(size) + ' pins, it hides the rest from guests.')
                print('To see them all, use cookies or browser, the README tells how.')
        if len(Data.listed) > 0:
            print('Pins on the board: ' + str(len(Data.listed)))
    if Data.online == 0 or Data.download == 0 or len(Data.listed) == 0:
        readfolder()


def addpin(pins, link, pin):
    if type(pin.get('board')) == dict:
        Data.sizes[pin['board'].get('id')] = pin['board'].get('pin_count') or 0
    extension = str(pin.get('extension')).lower()
    if extension in ['jpg', 'jpeg', 'png', 'webp', 'gif', 'bmp']:
        name = 'pinterest_' + re.sub('[^A-Za-z0-9_-]', '_', str(pin['id']))
        if (pin.get('count') or 1) > 1:
            name = name + '_' + str(pin.get('num'))
        small = link
        if 'i.pinimg.com/originals/' in link:
            small = link.replace('/originals/', '/736x/')
            small = small[:small.rindex('.')] + '.jpg'
            extension = 'jpg'
        name = name + '.' + extension
        page = 'https://www.pinterest.com/pin/' + str(pin['id']) + '/'
        if str(pin.get('seo_url'))[:5] == '/pin/':
            page = 'https://www.pinterest.com' + pin['seo_url']
        pins[name] = {
            'id': str(pin['id']),
            'pin_url': page,
            'title': clean(pin.get('title')) or clean(pin.get('grid_title')),
            'description': clean(pin.get('description')),
            'alt_text': clean(pin.get('auto_alt_text')) or clean(pin.get('seo_alt_text')),
            'link': clean(pin.get('link')),
            'image_url': link,
            'small_url': small
        }


def clean(text):
    if type(text) != str or text == 'None':
        return ''
    return ' '.join(text.split())


def readfolder():
    Data.listed = []
    Data.listedfrom = ''
    for path, folders, files in os.walk(Data.images):
        folders[:] = [folder for folder in folders if folder[0] != '.']
        for file in files:
            if file[0] != '.' and file.lower().split('.')[-1] in ['jpg', 'jpeg', 'png', 'webp', 'gif', 'bmp']:
                Data.listed.append(os.path.relpath(path + '/' + file, Data.images).replace('\\', '/'))
    Data.listed.sort()
    if len(Data.listed) > 0:
        print('Pictures on this computer: ' + str(len(Data.listed)))


def pickpins():
    Data.files = Data.listed.copy()
    if Data.shuffle == 1:
        Data.files.sort()
        random.seed(Data.seed)
        random.shuffle(Data.files)
        print('The order is random, seed ' + str(Data.seed) + ' brings it back.')
    if Data.limit > 0 and Data.limit < len(Data.files):
        Data.files = Data.files[:Data.limit]
        print('Only ' + str(Data.limit) + ' of them will be scanned.')


def downloadpins():
    todo = []
    for file in Data.files:
        if file in Data.pins and os.path.exists(Data.images + '/' + file) == False:
            todo.append(file)
    if len(todo) > 0:
        os.makedirs(Data.images, exist_ok=True)
        pool = ThreadPoolExecutor(8)
        bar = tqdm(total=len(todo), desc='Downloading', unit=' pins')
        for i in range(0, len(todo), 8):
            for done in pool.map(downloadpin, todo[i:i + 8]):
                bar.update(1)
        bar.close()
        pool.shutdown()
        lost = 0
        for file in todo:
            if os.path.exists(Data.images + '/' + file) == False:
                lost = lost + 1
        if lost > 0:
            print('Left out, could not be downloaded: ' + str(lost))


def downloadpin(file):
    pin = Data.pins[file]
    f = open(Data.images + '/' + file + '.json', 'w', encoding='utf-8')
    f.write(json.dumps(pin, ensure_ascii=False, indent=1))
    f.close()
    for link in [pin['small_url'], pin['small_url'], pin['image_url'], pin['image_url']]:
        if os.path.exists(Data.images + '/' + file) == False:
            getpicture(link, Data.images + '/' + file)


def getpicture(link, file):
    try:
        request = urllib.request.Request(link, headers={'User-Agent': 'Mozilla/5.0'})
        picture = urllib.request.urlopen(request, timeout=30).read()
        f = open(file + '.part', 'wb')
        f.write(picture)
        f.close()
        os.replace(file + '.part', file)
    except (OSError, http.client.HTTPException):
        time.sleep(1)


def readpins():
    Data.pfile = []
    Data.pkey = []
    Data.purl = []
    Data.plink = []
    Data.ptitle = []
    Data.ptext = []
    Data.pcopies = []
    Data.porder = []
    for file in Data.files:
        path = os.path.abspath(Data.images + '/' + file)
        if os.path.exists(path):
            pin = {}
            if os.path.exists(path + '.json'):
                f = open(path + '.json', 'r', encoding='utf-8')
                pin = json.loads(f.read())
                f.close()
            key = file + '|' + str(os.path.getsize(path))
            title = clean(pin.get('title'))
            text = clean(pin.get('description')) or clean(pin.get('alt_text'))
            if text == title:
                text = ''
            page = clean(pin.get('pin_url'))
            if re.match('https?://', page) == None:
                page = ''
            link = clean(pin.get('link'))
            if re.match('https?://', link) == None:
                link = ''
            Data.pfile.append(path)
            Data.pkey.append(hashlib.sha1(key.encode('utf-8')).hexdigest()[:16])
            Data.purl.append(page)
            Data.plink.append(link)
            Data.ptitle.append(title[:200])
            Data.ptext.append(text[:400])
            Data.pcopies.append([])


def keeppins(keep):
    Data.pfile = [Data.pfile[i] for i in keep]
    Data.pkey = [Data.pkey[i] for i in keep]
    Data.purl = [Data.purl[i] for i in keep]
    Data.plink = [Data.plink[i] for i in keep]
    Data.ptitle = [Data.ptitle[i] for i in keep]
    Data.ptext = [Data.ptext[i] for i in keep]
    Data.pcopies = [Data.pcopies[i] for i in keep]
