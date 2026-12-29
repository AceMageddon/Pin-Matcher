import csv
import json
import os
import pathlib
import pinterest
import re
import shutil
import time
from data import Data
from tqdm import tqdm


def reportfile():
    name = 'report'
    if Data.query != '':
        name = os.path.splitext(os.path.basename(Data.query))[0]
    if Data.name != '':
        name = re.sub(r'[<>:"/\\|?*]+', '_', Data.name)
    return os.path.abspath(Data.folder + '/' + name)


def countresults():
    if Data.results == 0 or Data.results > len(Data.pfile):
        return len(Data.pfile)
    return Data.results


def writereport():
    pins = []
    for i in range(len(Data.pfile)):
        pin = {
            'thumb': 'thumbs/' + Data.pkey[i] + '.jpg',
            'picture': 'images/' + os.path.basename(Data.pfile[i]),
            'file': Data.pfile[i],
            'page': Data.purl[i],
            'link': Data.plink[i],
            'title': Data.ptitle[i],
            'text': Data.ptext[i],
            'copies': Data.pcopies[i],
            'value': Data.pvalue[i].round(5).tolist(),
            'percent': Data.ppercent[i].round().tolist()
        }
        if Data.online == 0:
            pin['picture'] = pathlib.Path(Data.pfile[i]).as_uri()
        if Data.aboutweight > 0:
            pin['about'] = round(float(Data.pabout[i]), 5)
            pin['aboutpercent'] = round(float(Data.paboutpercent[i]))
        if Data.likeweight > 0:
            pin['like'] = round(float(Data.plike[i]), 5)
            pin['likepercent'] = round(float(Data.plikepercent[i]))
        pins.append(pin)
    text = {
        'board': Data.board,
        'online': Data.online,
        'model': Data.modelname,
        'time': time.strftime('%d.%m.%Y %H:%M'),
        'results': countresults(),
        'shuffle': Data.shuffle,
        'seed': Data.seed,
        'labels': Data.klabel,
        'phrases': Data.kphrases,
        'opposites': Data.kopposite,
        'weights': Data.kweight,
        'avoid': Data.kavoid,
        'strength': Data.kstrength,
        'about': Data.about,
        'ownabout': Data.ownabout,
        'aboutweight': Data.aboutweight,
        'like': Data.like,
        'likeweight': Data.likeweight,
        'pins': pins
    }
    f = open(Data.root + '/report.html', 'r', encoding='utf-8')
    page = f.read()
    f.close()
    page = page.replace('PIN_MATCHER_DATA', json.dumps(text, ensure_ascii=False).replace('<', '\\u003c'))
    f = open(reportfile() + '.html', 'w', encoding='utf-8')
    f.write(page)
    f.close()


def writetable():
    f = open(reportfile() + '.csv', 'w', newline='', encoding='utf-8-sig')
    table = csv.writer(f)
    row = ['place', 'score', 'pin', 'file', 'title']
    for i in range(len(Data.klabel)):
        if Data.kavoid[i] == 0:
            row.append(Data.klabel[i] + ' %')
        if Data.kavoid[i] == 1:
            row.append(Data.klabel[i] + ' (avoid) %')
    if Data.aboutweight > 0:
        row.append('whole picture %')
    if Data.likeweight > 0:
        row.append('like %')
    table.writerow(row)
    for place in range(countresults()):
        i = Data.porder[place]
        title = Data.ptitle[i]
        if title[:1] in ['=', '+', '-', '@']:
            title = "'" + title
        row = [place + 1, round(float(Data.pscore[i]), 1), Data.purl[i], Data.pfile[i], title]
        for k in range(len(Data.klabel)):
            row.append(round(Data.ppercent[i, k]))
        if Data.aboutweight > 0:
            row.append(round(Data.paboutpercent[i]))
        if Data.likeweight > 0:
            row.append(round(Data.plikepercent[i]))
        table.writerow(row)
    f.close()


def showbest():
    count = min(10, countresults())
    print('')
    print('The best ' + str(count) + ' of ' + str(len(Data.pfile)) + ' pins:')
    for place in range(count):
        i = Data.porder[place]
        strong = []
        for k in range(len(Data.klabel)):
            if Data.kavoid[k] == 0 and Data.kweight[k] > 0 and Data.ppercent[i, k] >= 70 and Data.pvalue[i, k] >= 0.5:
                strong.append([-Data.kweight[k] * Data.pvalue[i, k], Data.klabel[k]])
        strong.sort()
        print(str(place + 1) + '. ' + str(round(Data.pscore[i])) + ' points - ' + (Data.purl[i] or Data.pfile[i]))
        if len(strong) > 0:
            print('   strong in ' + ', '.join([word[1] for word in strong[:4]]))
    weak = []
    for k in range(len(Data.klabel)):
        if Data.kstrength[k] < 0.7 and Data.kweight[k] > 0:
            weak.append(Data.klabel[k])
    print('')
    if len(weak) > 0:
        print('The model hardly sees a difference between your pins in: ' + ', '.join(weak))
        print('Describe it with words that can be seen, for example Melee = holding a sword')
        print('')
    print('Page:  ' + reportfile() + '.html')
    print('Table: ' + reportfile() + '.csv')


def freename(folder, name):
    while os.path.exists(folder + '/' + name):
        name = os.path.splitext(name)[0] + '_' + os.path.splitext(name)[1]
    return name


def exportpins():
    Data.export = 0
    folder = Data.exportfolder
    if folder == '':
        folder = reportfile() + '_top' + str(countresults())
    os.makedirs(folder, exist_ok=True)
    if os.path.exists(folder + '/pinmatcher.txt'):
        f = open(folder + '/pinmatcher.txt', 'r', encoding='utf-8')
        lines = f.read().split('\n')
        f.close()
        for line in lines:
            old = folder + '/' + os.path.basename(line.split('|')[0])
            if '|' in line and os.path.isfile(old) and str(os.path.getsize(old)) == line.split('|')[1]:
                os.remove(old)
    names = []
    for place in tqdm(range(countresults()), desc='Copying', unit=' pins'):
        i = Data.porder[place]
        name = str(place + 1).zfill(3) + '_' + str(round(Data.pscore[i])) + '_' + os.path.basename(Data.pfile[i])
        copied = 0
        if Data.fullsize == 1 and os.path.exists(Data.pfile[i] + '.json'):
            f = open(Data.pfile[i] + '.json', 'r', encoding='utf-8')
            link = json.loads(f.read()).get('image_url', '')
            f.close()
            if link != '':
                bigname = freename(folder, os.path.splitext(name)[0] + os.path.splitext(link)[1])
                pinterest.getpicture(link, folder + '/' + bigname)
                if os.path.exists(folder + '/' + bigname):
                    name = bigname
                    copied = 1
        if copied == 0:
            name = freename(folder, name)
            shutil.copy(Data.pfile[i], folder + '/' + name)
        names.append(name + '|' + str(os.path.getsize(folder + '/' + name)))
    f = open(folder + '/pinmatcher.txt', 'w', encoding='utf-8')
    f.write('\n'.join(names))
    f.close()
    print('The best ' + str(len(names)) + ' pins are copied into ' + os.path.abspath(folder))
