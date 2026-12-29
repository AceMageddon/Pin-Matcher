from data import Data


def readkeywords():
    Data.klabel = []
    Data.kphrases = []
    Data.kopposite = []
    Data.kweight = []
    Data.kavoid = []
    Data.about = []
    Data.avoid = 0
    if Data.query != '':
        lines = []
        try:
            f = open(Data.query, 'r', encoding='utf-8-sig')
            lines = f.read().split('\n')
            f.close()
        except (OSError, UnicodeDecodeError):
            print("I'm sorry, the file " + Data.query + " can't be read, please save it in UTF-8 and try again.")
        for line in lines:
            readline(line)
    Data.avoid = 0
    for line in Data.typed:
        readline(line)


def readline(line):
    line = line.replace('\t', ' ').strip()
    if line[:1] == '#':
        line = ''
    if ' #' in line:
        line = line[:line.index(' #')].strip()
    if line.lower() == '[avoid]':
        Data.avoid = 1
        line = ''
    if line.lower() == '[want]':
        Data.avoid = 0
        line = ''
    if '>' in line:
        if line[line.index('>') + 1:].strip() != '':
            Data.about.append(line[line.index('>') + 1:].strip())
        line = line[:line.index('>')]
    parts = line.split(',')
    if '=' in line:
        parts = [line]
    if ';' in line:
        parts = line.split(';')
    for part in parts:
        if part.strip(' -!') != '':
            readkeyword(part.strip())


def readkeyword(text):
    avoid = Data.avoid
    weight = 1
    opposite = []
    own = 0
    if text[0] == '-' or text[0] == '!':
        avoid = 1
        text = text[1:].strip()
    if '*' in text:
        number = text[text.rindex('*') + 1:].strip()
        if number.replace('.', '', 1).isdigit():
            weight = float(number)
            text = text[:text.rindex('*')].strip()
    label = text
    if '=' in text:
        own = 1
        label = text[:text.index('=')].strip()
        text = text[text.index('=') + 1:].strip()
        if '*' in label:
            number = label[label.rindex('*') + 1:].strip()
            if number.replace('.', '', 1).isdigit():
                weight = float(number)
                label = label[:label.rindex('*')].strip()
    text = text.replace(' vs. ', ' vs ')
    if ' vs ' in text:
        own = 1
        opposite = text[text.index(' vs ') + 4:].split('|')
        text = text[:text.index(' vs ')]
    if weight == int(weight):
        weight = int(weight)
    phrases = [phrase.strip() for phrase in text.split('|') if phrase.strip() != '']
    opposite = [phrase.strip() for phrase in opposite if phrase.strip() != '']
    if len(phrases) == 0:
        phrases = [label]
    if label == '':
        label = phrases[0]
    place = -1
    for i in range(len(Data.klabel)):
        if Data.klabel[i].lower() == label.lower():
            place = i
    if place == -1 and label != '':
        Data.klabel.append(label)
        Data.kphrases.append(phrases)
        Data.kopposite.append(opposite)
        Data.kweight.append(weight)
        Data.kavoid.append(avoid)
    if place != -1:
        Data.kweight[place] = weight
        Data.kavoid[place] = avoid
        if own == 1:
            Data.kphrases[place] = phrases
            Data.kopposite[place] = opposite


def showkeywords():
    wanted = []
    avoided = []
    for i in range(len(Data.klabel)):
        text = Data.klabel[i]
        if Data.kweight[i] != 1:
            text = text + ' x' + str(Data.kweight[i])
        if Data.kavoid[i] == 0:
            wanted.append(text)
        if Data.kavoid[i] == 1:
            avoided.append(text)
    if len(wanted) > 0:
        print('Looking for: ' + ', '.join(wanted))
    if len(avoided) > 0:
        print('Avoiding: ' + ', '.join(avoided))
    if len(Data.about) > 0:
        print('The whole picture: ' + ' / '.join(Data.about))
    if len(Data.like) > 0:
        print('Something like: ' + ', '.join(Data.like))
